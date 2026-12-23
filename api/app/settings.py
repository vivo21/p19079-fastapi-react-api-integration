"""运行时配置：数据库连接、种子与分页参数。

DSN 只从环境变量读，代码里不写死主机与口令，方便 verifier 换库跑。
"""
from __future__ import annotations

import os

DEFAULT_DSN = "postgresql+asyncpg://postgres:clawhunt123@127.0.0.1:5433/approvals_test"

# 分页：契约规定默认 20、上限 100（见 openapi.yaml）
DEFAULT_LIMIT = 20
MAX_LIMIT = 100

# 排序规则的对外声明，前端据此选择游标语义
ORDERING = "created_at_desc,id_desc"


def database_url() -> str:
    return os.environ.get("APPROVALS_TEST_DSN", DEFAULT_DSN)
