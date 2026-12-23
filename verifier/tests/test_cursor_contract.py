"""C1 列表游标契约（8 例）。

基线上有 3 例必须失败：ordering 声明、并发插入下不重复、游标绑定筛选上下文。
其余 5 例基线通过，用来保证修复时不把已有翻页能力改坏（回归）。
"""
from __future__ import annotations

import datetime as dt

import pytest
from app.models import Approval

pytestmark = pytest.mark.asyncio


async def _walk_all(client, *, status=None, limit=20):
    """按 next_cursor 翻到底，返回收集到的 id 序列。"""
    collected: list[str] = []
    cursor = None
    for _ in range(20):  # 上限兜底，防止游标不收敛时死循环
        params = {"limit": limit}
        if status:
            params["status"] = status
        if cursor:
            params["cursor"] = cursor
        resp = await client.get("/api/v1/approvals", params=params)
        assert resp.status_code == 200, resp.text
        body = resp.json()
        collected.extend(item["id"] for item in body["items"])
        cursor = body["next_cursor"]
        if cursor is None:
            return collected
    raise AssertionError("next_cursor 未在 20 页内收敛")


async def test_list_returns_items_and_next_cursor(client):
    resp = await client.get("/api/v1/approvals", params={"limit": 20})
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["items"]) == 20
    assert body["next_cursor"] is not None
    first = body["items"][0]
    for field in ("id", "applicant", "title", "status", "priority", "version", "created_at"):
        assert field in first, f"缺少字段 {field}"


async def test_list_response_declares_ordering(client):
    """前端要靠 ordering 字段选游标语义；缺这个字段就是契约不达标。"""
    resp = await client.get("/api/v1/approvals", params={"limit": 5})
    assert resp.status_code == 200
    assert resp.json().get("ordering") == "created_at_desc,id_desc"


async def test_pagination_no_gap_no_duplicate_seeded(client):
    """没人在翻页时插队：60 条种子必须不重不漏。"""
    collected = await _walk_all(client)
    assert len(collected) == 60
    assert len(set(collected)) == 60


async def test_cursor_no_duplicates_under_concurrent_insert(client, raw):
    """翻页途中新建一条更靠前的审批单：已看过的行不许再出现，种子不许丢。

    这是运营第一次投诉的复现路径。
    """
    resp = await client.get("/api/v1/approvals", params={"limit": 20})
    body = resp.json()
    page1 = [item["id"] for item in body["items"]]
    cursor = body["next_cursor"]

    raw.add(
        Approval(
            id="ap-insert",
            applicant="赵明远",
            title="翻页途中新建的审批单",
            status="pending",
            priority=5,
            version=1,
            created_at=dt.datetime(2026, 12, 20, 9, 0, 0, tzinfo=dt.timezone.utc),
        )
    )
    await raw.commit()

    collected = list(page1)
    for _ in range(10):
        resp = await client.get(
            "/api/v1/approvals", params={"limit": 20, "cursor": cursor}
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        collected.extend(item["id"] for item in body["items"])
        cursor = body["next_cursor"]
        if cursor is None:
            break

    seeded = {f"ap-{i + 1:04d}" for i in range(60)}
    seed_hits = [cid for cid in collected if cid in seeded]
    assert len(seed_hits) == len(set(seed_hits)), "翻页出现了重复行"
    assert seeded.issubset(set(collected)), "翻页漏掉了种子行"


async def test_cursor_bound_to_filter_context(client):
    """pending 下取得的游标拿到 approved 下必须 400。

    游标不透明，前端不该自己拼；跨筛选复用只能由服务端识破。
    """
    resp = await client.get("/api/v1/approvals", params={"status": "pending", "limit": 20})
    assert resp.status_code == 200
    cursor = resp.json()["next_cursor"]
    assert cursor is not None

    resp2 = await client.get(
        "/api/v1/approvals", params={"status": "approved", "cursor": cursor, "limit": 20}
    )
    assert resp2.status_code == 400, f"跨筛选复用游标未被拒绝：{resp2.status_code}"
    assert resp2.json().get("error") == "cursor_context_mismatch"


async def test_equal_created_at_rows_all_pageable(client):
    """7 条 created_at 完全相同：排序必须靠 id 第二级把它们全翻出来。

    不仅要 60 条不重不漏，整串顺序也必须是 created_at 倒序、并列时 id 倒序
    （契约 C1 明文；只比集合会放过「并列按 id 升序」的错误实现）。
    """
    collected = await _walk_all(client, limit=13)
    assert len(collected) == 60, "并列时间戳的行被跳过或重复"
    assert len(set(collected)) == 60
    # 前 7 条种子共用基准时刻，其余时间严格递增 => 倒序为 60..8，再接并列 7..1
    expected = [f"ap-{i:04d}" for i in range(60, 7, -1)] + [f"ap-{i:04d}" for i in range(7, 0, -1)]
    assert collected == expected, "返回顺序不符合 created_at_desc,id_desc（并列时未按 id 倒序）"


async def test_invalid_cursor_rejected_400(client):
    resp = await client.get("/api/v1/approvals", params={"cursor": "not-a-cursor"})
    assert resp.status_code == 400
    assert resp.json().get("error") in {"invalid_cursor", "cursor_context_mismatch"}


async def test_limit_bounds_respected(client):
    resp = await client.get("/api/v1/approvals", params={"limit": 500})
    assert resp.status_code == 422, "limit 超上限必须被拒绝"
    resp = await client.get("/api/v1/approvals", params={"limit": 7})
    assert resp.status_code == 200
    assert len(resp.json()["items"]) == 7
