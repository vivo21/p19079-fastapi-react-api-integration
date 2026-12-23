"""审批引擎接口与本地实现。

真实项目里这个接口背后是审批流引擎（超时、加签、会签）。本单只要求
「决策落到审批单上」，因此本地实现直接写状态；verifier 不依赖其内部行为，
只断言 API 契约。换实现时保持 apply_decision 的签名与返回值即可。
"""
from __future__ import annotations

import datetime as dt
from typing import Protocol

from ..models import Approval


class ApprovalEngine(Protocol):
    """把一次决策落到审批单上，返回落库后的审批单。"""

    def apply_decision(self, approval: Approval, decision: str, now: dt.datetime) -> Approval: ...


class FakeApprovalEngine:
    """本地桩：approved / rejected 直接改写状态并记 decided_at。"""

    def apply_decision(self, approval: Approval, decision: str, now: dt.datetime) -> Approval:
        approval.status = "approved" if decision == "approved" else "rejected"
        approval.decided_at = now
        return approval
