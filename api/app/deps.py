"""依赖注入：当前用户与审批引擎。

两处桩替换点：
- get_current_user：真实环境接 SSO，本单固定返回测试用户，verifier 不碰。
- get_engine：审批流引擎接口。本地用 FakeApprovalEngine，只负责把状态写回，
  不引入审批流本体（见 TASK.md 的排除项）。
"""
from __future__ import annotations

from dataclasses import dataclass

from .services.engine import ApprovalEngine, FakeApprovalEngine


@dataclass(frozen=True)
class CurrentUser:
    user_id: str
    display: str
    can_decide: bool


def get_current_user() -> CurrentUser:
    """桩：真实环境在此处换 SSO 校验结果。"""
    return CurrentUser(user_id="u-test-001", display="测试审批员", can_decide=True)


_engine = FakeApprovalEngine()


def get_engine() -> ApprovalEngine:
    return _engine
