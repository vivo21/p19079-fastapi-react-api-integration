"""C2 决策幂等契约（7 例）。

基线上 4 例必须失败：键必填、同键只落一行、重放返回同一个 decision_id、
同键跨目标 409。其余 3 例基线通过，守住决策接口本来就能用的部分。
"""
from __future__ import annotations

import pytest
from sqlalchemy import func, select

from app.models import Decision

pytestmark = pytest.mark.asyncio


async def _decide(client, approval_id: str, key: str | None, decision: str = "approved", comment: str | None = None):
    headers = {} if key is None else {"Idempotency-Key": key}
    return await client.post(
        f"/api/v1/approvals/{approval_id}/decision",
        json={"decision": decision, "comment": comment},
        headers=headers,
    )


async def _decision_count(db) -> int:
    """开新会话数行数：绕开读事务的快照，确保看到的是刚提交的写入。"""
    async with db() as session:
        return int((await session.execute(select(func.count()).select_from(Decision))).scalar_one())


async def test_decision_success_200(client):
    resp = await _decide(client, "ap-0001", "key-a", comment="同意")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    for field in ("decision_id", "approval_id", "decision", "version"):
        assert field in body, f"缺少字段 {field}"
    assert body["approval_id"] == "ap-0001"
    assert body["decision"] == "approved"


async def test_decision_requires_idempotency_key(client):
    resp = await _decide(client, "ap-0001", None)
    assert resp.status_code == 422, f"缺 Idempotency-Key 未被拒绝：{resp.status_code}"


async def test_decision_idempotent_same_key(client, db):
    """连点两次：只允许一行决策落库。"""
    r1 = await _decide(client, "ap-0002", "key-dbl")
    assert r1.status_code == 200, r1.text
    r2 = await _decide(client, "ap-0002", "key-dbl")
    assert r2.status_code == 200, r2.text
    assert await _decision_count(db) == 1, "同键两次请求产生了不止一条决策"


async def test_decision_replay_returns_same_decision_id(client):
    """重放不只是「别再建一条」，响应还必须把首次的 decision_id 带回来。"""
    r1 = await _decide(client, "ap-0003", "key-replay")
    r2 = await _decide(client, "ap-0003", "key-replay")
    assert r1.status_code == 200 and r2.status_code == 200
    assert r1.json()["decision_id"] == r2.json()["decision_id"], "重放换了决策号，出账还是对不上"


async def test_decision_same_key_other_target_409(client):
    r1 = await _decide(client, "ap-0004", "key-cross")
    assert r1.status_code == 200
    r2 = await _decide(client, "ap-0005", "key-cross")
    assert r2.status_code == 409, f"同键换目标未被拒绝：{r2.status_code}"
    assert r2.json().get("error") == "idempotency_key_reused"


async def test_decision_different_keys_create_two_rows(client, db):
    r1 = await _decide(client, "ap-0006", "key-x")
    r2 = await _decide(client, "ap-0006", "key-y")
    assert r1.status_code == 200 and r2.status_code == 200
    assert await _decision_count(db) == 2, "不同键被错误合并了"


async def test_decision_unknown_approval_404(client):
    resp = await _decide(client, "ap-9999", "key-404")
    assert resp.status_code == 404
