"""ORM 表。

两张表都从第 2 轮就存在：decision_keys 当时只用来「记一笔请求号」，
没有唯一约束，所以拦不住重复决策——这是初始 workspace 的已知缺陷之一。
"""
from __future__ import annotations

import datetime as dt

from sqlalchemy import DateTime, Index, Integer, String, Text, UniqueConstraint, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Approval(Base):
    __tablename__ = "approvals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    applicant: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    # 软删与业务状态分离：status 是审批结果，deleted_at 是数据清理
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default=text("'pending'"))
    priority: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("5"))
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    # 乐观锁版本：初始 workspace 里存在但从未参与写入判断
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    decided_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        # keyset 分页依赖这个复合索引；(created_at, id) 倒序
        Index("ix_approvals_created_at_id", "created_at", "id"),
        Index("ix_approvals_status", "status"),
    )


class DecisionKey(Base):
    __tablename__ = "decision_keys"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    idem_key: Mapped[str] = mapped_column(String(128), nullable=False)
    approval_id: Mapped[str] = mapped_column(String(36), nullable=False)
    decision_id: Mapped[str] = mapped_column(String(36), nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )

    __table_args__ = (
        # 初始 workspace 只有普通索引；参考解改为唯一约束（见 solution/api.patch）
        Index("ix_decision_keys_idem", "idem_key"),
    )


class Decision(Base):
    __tablename__ = "decisions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    approval_id: Mapped[str] = mapped_column(String(36), nullable=False)
    decision: Mapped[str] = mapped_column(String(16), nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )

    __table_args__ = (Index("ix_decisions_approval", "approval_id"),)
