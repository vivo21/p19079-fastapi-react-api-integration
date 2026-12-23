"""初始表结构：approvals / decision_keys / decisions

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-22

decision_keys 在这一版只有普通索引（拦不住重复决策），这是初始 workspace
的既有状态，缺陷修复在后续版本里做。
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "approvals",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("applicant", sa.String(64), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default=sa.text("'pending'")),
        sa.Column("priority", sa.Integer, nullable=False, server_default=sa.text("5")),
        sa.Column("note", sa.Text, nullable=True),
        sa.Column("version", sa.Integer, nullable=False, server_default=sa.text("1")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_approvals_created_at_id", "approvals", ["created_at", "id"])
    op.create_index("ix_approvals_status", "approvals", ["status"])

    op.create_table(
        "decision_keys",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("idem_key", sa.String(128), nullable=False),
        sa.Column("approval_id", sa.String(36), nullable=False),
        sa.Column("decision_id", sa.String(36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    # 普通索引：只能加速查询，不保证同键唯一
    op.create_index("ix_decision_keys_idem", "decision_keys", ["idem_key"])

    op.create_table(
        "decisions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("approval_id", sa.String(36), nullable=False),
        sa.Column("decision", sa.String(16), nullable=False),
        sa.Column("comment", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_decisions_approval", "decisions", ["approval_id"])


def downgrade() -> None:
    op.drop_index("ix_decisions_approval", table_name="decisions")
    op.drop_table("decisions")
    op.drop_index("ix_decision_keys_idem", table_name="decision_keys")
    op.drop_table("decision_keys")
    op.drop_index("ix_approvals_status", table_name="approvals")
    op.drop_index("ix_approvals_created_at_id", table_name="approvals")
    op.drop_table("approvals")
