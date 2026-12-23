"""异步引擎与会话工厂。

引擎在模块级创建一次；verifier 通过环境变量换库，因此必须在导入前设好
APPROVALS_TEST_DSN（conftest 已保证）。
"""
from __future__ import annotations

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from .settings import database_url

engine = create_async_engine(database_url(), pool_pre_ping=True)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session
