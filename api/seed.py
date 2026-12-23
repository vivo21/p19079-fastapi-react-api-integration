"""种子数据：SEED=20261222，3 个申请人、60 条审批单。

7 条 created_at 完全相同，用来检验游标能否安全跨过排序键并列的行
（TASK.md C1）。数据全部合成，不含真实企业或个人信息。
"""
from __future__ import annotations

import asyncio
import datetime as dt
import random

from .db import SessionLocal, engine
from .models import Approval
from .settings import database_url  # noqa: F401  # 便于排障时确认连接来源

SEED = 20261222
APPLICANTS = ["赵明远", "林思彤", "陈启航"]
TITLES = [
    "季度采购预算追加",
    "差旅报销补充审批",
    "外包合同续签",
    "服务器扩容申请",
    "市场活动物料采购",
    "临时加班餐费",
    "培训费用申请",
    "设备报废处理",
]


def build_rows() -> list[dict]:
    rng = random.Random(SEED)
    # 基准时刻固定，避免种子数据随运行日期漂移
    base = dt.datetime(2026, 12, 1, 9, 0, 0, tzinfo=dt.timezone.utc)
    rows: list[dict] = []
    for i in range(60):
        # 前 7 条共用同一时刻（排序键并列），其余按分钟递增
        if i < 7:
            created = base
        else:
            created = base + dt.timedelta(minutes=(i - 6) * 37 + rng.randint(0, 9))
        rows.append(
            {
                "id": f"ap-{i + 1:04d}",
                "applicant": APPLICANTS[i % 3],
                "title": f"{TITLES[i % len(TITLES)]} #{i + 1:03d}",
                "status": "pending",
                "priority": rng.randint(1, 9),
                "note": None,
                "version": 1,
                "created_at": created,
                "decided_at": None,
            }
        )
    return rows


async def seed() -> None:
    async with SessionLocal() as session:
        for row in build_rows():
            session.add(Approval(**row))
        await session.commit()


def main() -> None:
    asyncio.run(seed())
    print(f"seeded 60 approvals (SEED={SEED}), 7 sharing one created_at")


if __name__ == "__main__":
    main()
