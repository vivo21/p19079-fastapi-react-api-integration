#!/usr/bin/env bash
# 一键跑完整 verifier（后端 pytest 24 例 + 前端 vitest 9 例）。
#
# 前置（本机，无需外网）：
#   - PostgreSQL 17.6 监听 127.0.0.1:5433，库 approvals_test（见下）
#   - Python 3.13：pip install -r api/requirements.txt
#   - Node 22：cd web && npm ci
#
# 用法：
#   bash verifier/run.sh
# 可用环境变量覆盖：
#   APPROVALS_TEST_DSN  默认 postgresql+asyncpg://postgres:clawhunt123@127.0.0.1:5433/approvals_test
#   PGPASSWORD          alembic 迁移用，默认 clawhunt123
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD

export APPROVALS_TEST_DSN=${APPROVALS_TEST_DSN:-postgresql+asyncpg://postgres:clawhunt123@127.0.0.1:5433/approvals_test}
export PGPASSWORD=${PGPASSWORD:-clawhunt123}

# 1) 建库（幂等：已存在则跳过）
PSQL=${PSQL_BIN:-psql}
if [ -d /d/pgsql/pgsql/bin ]; then PSQL=/d/pgsql/pgsql/bin/psql.exe; fi
"$PSQL" -h 127.0.0.1 -p 5433 -U postgres -tAc "select 1 from pg_database where datname='approvals_test'" | grep -q 1 \
  || "$PSQL" -h 127.0.0.1 -p 5433 -U postgres -c "create database approvals_test"

# 2) 后端依赖（若未装）
python -m pip install -q -r api/requirements.txt

# 3) 后端 verifier（表由 verifier/tests/conftest.py 每例重建灌种）
echo "=== pytest (backend, 24 cases) ==="
(cd verifier && python -m pytest -q); PY=$?

# 4) 前端 verifier（MSW 桩，不依赖后端进程）
echo "=== vitest (frontend, 9 cases) ==="
(cd web && [ -d node_modules ] || npm install --no-audit --no-fund && npx vitest run); JS=$?

echo "=== summary: pytest exit=$PY, vitest exit=$JS ==="
[ $PY -eq 0 ] && [ $JS -eq 0 ]
