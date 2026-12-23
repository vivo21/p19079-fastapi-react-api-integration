#!/usr/bin/env bash
# 一键跑完整 verifier（后端 pytest 24 例 + 前端 vitest 9 例）。
#
# 前置（本机，无需外网）：
#   - PostgreSQL 在 DSN 指定的地址可连（默认 127.0.0.1:5433，库 approvals_test）
#   - Python 3.13：pip install -r api/requirements.txt
#   - Node 22：cd web && npm ci
#
# 用法：
#   bash verifier/run.sh
# 可用环境变量覆盖：
#   APPROVALS_TEST_DSN  默认 postgresql+asyncpg://postgres:clawhunt123@127.0.0.1:5433/approvals_test
#                       建库步骤的 host / port / user / password / 库名都从这里解析，
#                       买家换端口或账号时不用改脚本
#   PSQL_BIN            默认 psql（本机若存在 /d/pgsql/pgsql/bin 自动用它）
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD

export APPROVALS_TEST_DSN=${APPROVALS_TEST_DSN:-postgresql+asyncpg://postgres:clawhunt123@127.0.0.1:5433/approvals_test}

# 1) 建库（幂等：已存在则跳过）。连接参数取自 DSN，不写死端口与账号。
eval "$(python - "$APPROVALS_TEST_DSN" <<'PY'
import shlex
import sys
import urllib.parse

raw = sys.argv[1]
# SQLAlchemy 的 postgresql+asyncpg:// 去掉驱动后缀后就是普通 URL
u = urllib.parse.urlsplit(raw.replace("+asyncpg", "", 1))
cfg = {
    "DB_HOST": u.hostname or "127.0.0.1",
    "DB_PORT": str(u.port or 5432),
    "DB_USER": urllib.parse.unquote(u.username or "postgres"),
    "DB_PASS": urllib.parse.unquote(u.password or ""),
    "DB_NAME": urllib.parse.unquote((u.path or "/approvals_test").lstrip("/")) or "approvals_test",
}
for key, value in cfg.items():
    print(f"{key}={shlex.quote(value)}")
PY
)"
export PGPASSWORD=${PGPASSWORD:-$DB_PASS}

PSQL=${PSQL_BIN:-psql}
if [ -d /d/pgsql/pgsql/bin ]; then PSQL=/d/pgsql/pgsql/bin/psql.exe; fi
if command -v "$PSQL" >/dev/null 2>&1 || [ -x "$PSQL" ]; then
  "$PSQL" -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -tAc "select 1 from pg_database where datname='$DB_NAME'" | grep -q 1 \
    || "$PSQL" -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -c "create database \"$DB_NAME\""
else
  echo "WARN: psql 不可用，跳过建库（假定库 $DB_NAME 已存在）" >&2
fi

# 2) 后端依赖（已装则跳过：离线环境不会卡在 pip 访问镜像上）
python - <<'PY' >/dev/null 2>&1 || python -m pip install -q -r api/requirements.txt
import alembic, asyncpg, fastapi, httpx, jsonschema, pydantic, pytest, pytest_asyncio, sqlalchemy, uvicorn, yaml
PY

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
