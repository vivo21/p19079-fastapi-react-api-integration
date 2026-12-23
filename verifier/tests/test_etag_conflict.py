"""C3 版本冲突契约（6 例）。

基线上 3 例必须失败：If-Match 必填、版本不符 409、409 响应带 current_version。
其余 3 例基线通过，守住字段校验与 404 这些既有行为。
"""
from __future__ import annotations

import pytest

pytestmark = pytest.mark.asyncio


async def _patch(client, approval_id: str, if_match: str | None, payload: dict):
    headers = {} if if_match is None else {"If-Match": if_match}
    return await client.patch(f"/api/v1/approvals/{approval_id}", json=payload, headers=headers)


async def test_update_with_matching_version_ok(client):
    resp = await client.get("/api/v1/approvals", params={"limit": 60})
    row = next(it for it in resp.json()["items"] if it["id"] == "ap-0010")
    assert row["version"] == 1

    r = await _patch(client, "ap-0010", "1", {"priority": 8})
    assert r.status_code == 200, r.text
    assert r.json()["priority"] == 8
    assert r.json()["version"] == 2, "version 必须自增"


async def test_update_requires_if_match(client):
    r = await _patch(client, "ap-0011", None, {"priority": 7})
    assert r.status_code == 422, f"缺 If-Match 未被拒绝：{r.status_code}"


async def test_update_version_mismatch_409(client):
    r = await _patch(client, "ap-0012", "4", {"priority": 6})
    assert r.status_code == 409, f"旧版本写入未被拒绝：{r.status_code}"


async def test_update_409_body_has_current_version(client):
    """前端要拿 current_version 决定重取哪一份，缺它就只能盲刷。"""
    r = await _patch(client, "ap-0013", "9", {"note": "旧数据覆盖"})
    assert r.status_code == 409
    body = r.json()
    assert body.get("error") == "version_conflict"
    assert body.get("current_version") == 1, f"current_version 不对：{body}"
    assert isinstance(body["current_version"], int)


async def test_update_field_validation_422(client):
    r = await _patch(client, "ap-0014", "1", {"priority": 99})
    assert r.status_code == 422, "priority 超范围必须被拒绝"


async def test_update_unknown_approval_404(client):
    r = await _patch(client, "ap-9998", "1", {"priority": 5})
    assert r.status_code == 404
