"""审批单查询服务：列表分页、决策、更新。

三个函数的对外行为对应 openapi.yaml。初始 workspace 的分页用偏移量游标，
决策不做幂等去重，更新不比对版本。
"""
from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Approval, Decision, DecisionKey
from ..services.cursor import CursorError, decode_cursor, encode_cursor


async def list_approvals(
    session: AsyncSession,
    *,
    status: str | None,
    cursor: str | None,
    limit: int,
) -> dict:
    """按 created_at 倒序取一页。

    游标是偏移量：先取总数再按 offset 切页。
    """
    stmt = select(Approval).order_by(Approval.created_at.desc(), Approval.id.desc())
    count_stmt = select(func.count()).select_from(Approval)
    if status is not None:
        stmt = stmt.where(Approval.status == status)
        count_stmt = count_stmt.where(Approval.status == status)

    total = int((await session.execute(count_stmt)).scalar_one())

    offset = 0
    if cursor is not None:
        offset = decode_cursor(cursor)

    rows = (await session.execute(stmt.limit(limit).offset(offset))).scalars().all()

    next_offset = offset + limit
    next_cursor = encode_cursor(next_offset) if next_offset < total else None
    return {"items": rows, "next_cursor": next_cursor}


async def create_decision(
    session: AsyncSession,
    *,
    approval_id: str,
    decision: str,
    comment: str | None,
    idem_key: str | None,
    engine,
    now: dt.datetime,
) -> dict:
    """建立一条决策。

    idem_key 收下但只落一条记录，不做去重也不做重放：连点两次就是两条记录、
    两个 decision_id（trajectory.md 第 2 轮的现象）。
    """
    approval = await session.get(Approval, approval_id)
    if approval is None:
        return {"kind": "not_found"}

    row = Decision(
        id=f"dec-{uuid.uuid4().hex[:12]}",
        approval_id=approval_id,
        decision=decision,
        comment=comment,
        created_at=now,
    )
    session.add(row)
    approval = engine.apply_decision(approval, decision, now)
    if idem_key:
        session.add(
            DecisionKey(
                id=f"key-{uuid.uuid4().hex[:12]}",
                idem_key=idem_key,
                approval_id=approval_id,
                decision_id=row.id,
                created_at=now,
            )
        )
    await session.commit()
    return {
        "kind": "ok",
        "decision_id": row.id,
        "approval_id": approval.id,
        "decision": decision,
        "version": approval.version,
    }


async def update_approval(
    session: AsyncSession,
    *,
    approval_id: str,
    priority: int | None,
    note: str | None,
    if_match: str | None,
) -> dict:
    """改优先级/备注。

    version 只是被自增，从未参与写入判断（trajectory.md 第 3 轮：旧数据覆盖
    了新改动，前端还蒙在鼓里）。
    """
    approval = await session.get(Approval, approval_id)
    if approval is None:
        return {"kind": "not_found"}

    if priority is not None:
        approval.priority = priority
    if note is not None:
        approval.note = note
    approval.version = approval.version + 1
    await session.commit()
    return {"kind": "ok", "approval": approval}


__all__ = ["list_approvals", "create_decision", "update_approval", "CursorError"]
