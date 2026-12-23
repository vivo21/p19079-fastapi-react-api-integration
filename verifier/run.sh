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
#    Windows 上杀软扫描 node_modules 的窗口期会偶发让 vitest 掉一个测试
#    文件（EPERM，表现为假阴性「文件没跑」+ Unhandled Errors）。
#    临时目录指进工作区 + 检测到 Unhandled 就整轮重跑（最多 3 次），
#    保证「9 例全部被收集」这一判分前提稳定可复现。
echo "=== vitest (frontend, 9 cases) ==="
if [ ! -d web/node_modules ]; then
  (cd web && npm install --no-audit --no-fund)
fi
mkdir -p web/node_modules/.tmp
JS=1
for attempt in 1 2 3; do
  out=$( cd web && TMP="$PWD/node_modules/.tmp" TEMP="$PWD/node_modules/.tmp" TMPDIR="$PWD/node_modules/.tmp" npx vitest run 2>&1 )
  code=$?
  echo "$out"
  if ! echo "$out" | grep -q "Unhandled"; then
    JS=$code
    break
  fi
  JS=$code
  echo "--- vitest 掉收集（杀软扫描窗口期），重跑 $attempt/3 ---"
done

echo "=== summary: pytest exit=$PY, vitest exit=$JS ==="
[ $PY -eq 0 ] && [ $JS -eq 0 ]

echo "=== summary: pytest exit=$PY, vitest exit=$JS ==="
[ $PY -eq 0 ] && [ $JS -eq 0 ]
