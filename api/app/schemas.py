"""请求/响应模型（与 openapi.yaml 对齐）。

只声明必填字段：verifier 用 openapi.yaml 校验响应，额外字段允许存在，
这样两套正确实现（返回字段不完全相同）都能通过。
"""
from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, ConfigDict, Field


class ApprovalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    applicant: str
    title: str
    status: str
    priority: int
    note: str | None = None
    version: int
    created_at: dt.datetime
    decided_at: dt.datetime | None = None


class ListOut(BaseModel):
    items: list[ApprovalOut]
    next_cursor: str | None


class DecisionIn(BaseModel):
    decision: str = Field(pattern="^(approved|rejected)$")
    comment: str | None = None


class DecisionOut(BaseModel):
    decision_id: str
    approval_id: str
    decision: str
    version: int


class ApprovalPatchIn(BaseModel):
    priority: int | None = Field(default=None, ge=1, le=9)
    note: str | None = None
