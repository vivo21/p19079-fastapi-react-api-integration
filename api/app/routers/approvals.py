"""路由层：三个端点，路径与参数名严格按 openapi.yaml。

初始 workspace 的形态：Idempotency-Key 与 If-Match 作为可选头收下，
但都不参与判断（框架文档里它们是可选参数）。参考解把两者改为必填
（见 solution/api.patch）。
"""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import get_session
from ..deps import CurrentUser, get_current_user, get_engine
from ..schemas import ApprovalOut, ApprovalPatchIn, DecisionIn, DecisionOut, ListOut
from ..services.approvals import create_decision, list_approvals, update_approval
from ..services.cursor import CursorError
from ..settings import DEFAULT_LIMIT, MAX_LIMIT

router = APIRouter(prefix="/api/v1")


@router.get("/approvals", response_model=ListOut)
async def get_approvals(
    status: str | None = Query(default=None, pattern="^(pending|approved|rejected)$"),
    cursor: str | None = Query(default=None),
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    session: AsyncSession = Depends(get_session),
    user: CurrentUser = Depends(get_current_user),
):
    try:
        page = await list_approvals(session, status=status, cursor=cursor, limit=limit)
    except CursorError as exc:
        return JSONResponse(status_code=400, content={"error": exc.code})
    return page


@router.post("/approvals/{approval_id}/decision", response_model=DecisionOut)
async def post_decision(
    approval_id: str,
    payload: DecisionIn,
    request: Request,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    session: AsyncSession = Depends(get_session),
    user: CurrentUser = Depends(get_current_user),
    engine=Depends(get_engine),
):
    result = await create_decision(
        session,
        approval_id=approval_id,
        decision=payload.decision,
        comment=payload.comment,
        idem_key=idempotency_key,
        engine=engine,
        now=dt.datetime.now(dt.timezone.utc),
    )
    if result["kind"] == "not_found":
        return JSONResponse(status_code=404, content={"error": "approval_not_found"})
    return result


@router.patch("/approvals/{approval_id}", response_model=ApprovalOut)
async def patch_approval(
    approval_id: str,
    payload: ApprovalPatchIn,
    request: Request,
    if_match: str | None = Header(default=None, alias="If-Match"),
    session: AsyncSession = Depends(get_session),
    user: CurrentUser = Depends(get_current_user),
):
    if payload.priority is None and payload.note is None:
        return JSONResponse(status_code=422, content={"error": "empty_patch"})
    result = await update_approval(
        session,
        approval_id=approval_id,
        priority=payload.priority,
        note=payload.note,
        if_match=if_match,
    )
    if result["kind"] == "not_found":
        return JSONResponse(status_code=404, content={"error": "approval_not_found"})
    return result["approval"]
