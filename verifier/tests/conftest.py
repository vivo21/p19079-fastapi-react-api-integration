"""verifier 公共夹具。

约定：
- 每个用例开始前重建表并灌入种子（60 条，其中 7 条 created_at 并列），
  用例之间互不残留。
- 库由 APPROVALS_TEST_DSN 指定（run.sh 设 approvals_test），未设时用
  api/app/settings.py 的默认值。
- 种子直接走 ORM，不依赖被测实现的写路径，因此被测方改坏写入接口
  不会让夹具一起坏掉。
"""
from __future__ import annotations

import datetime as dt
import os
import sys
from pathlib import Path

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "api"))

from app.db import engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base  # noqa: E402

SEED_COUNT = 60
TIE_COUNT = 7
BASE_TIME = dt.datetime(2026, 12, 1, 9, 0, 0, tzinfo=dt.timezone.utc)


def seed_rows() -> list[dict]:
    """与 api/seed.py 同样的形状，但独立生成，不 import 被测方的种子。"""
    rows = []
    for i in range(SEED_COUNT):
        created = BASE_TIME if i < TIE_COUNT else BASE_TIME + dt.timedelta(minutes=(i - 6) * 37 + (i % 10))
        rows.append(
            {
                "id": f"ap-{i + 1:04d}",
                "applicant": ["赵明远", "林思彤", "陈启航"][i % 3],
                "title": f" verifier 审批单 #{i + 1:03d}",
                "status": "pending",
                "priority": (i % 9) + 1,
                "note": None,
                "version": 1,
                "created_at": created,
                "decided_at": None,
            }
        )
    return rows


@pytest_asyncio.fixture
async def db():
    from sqlalchemy.ext.asyncio import async_sessionmaker

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as session:
        for row in seed_rows():
            from app.models import Approval

            session.add(Approval(**row))
        await session.commit()
    yield maker
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client(db):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def raw(db):
    """直连数据库的会话，用来独立核对落库行数（不看被测方的响应）。"""
    async with db() as session:
        yield session


def seeded_ids() -> list[str]:
    return [f"ap-{i + 1:04d}" for i in range(SEED_COUNT)]
