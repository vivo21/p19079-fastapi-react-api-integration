【单号 19079 · FastAPI + React 接口联调题包（游标翻页 / 决策幂等 / 版本冲突 409）】delivering / 2026-12-23

一道完整的「FastAPI + React·接口联调」题：审批台三处契约缺陷（假游标翻页 /
决策不幂等 / 更新无版本校验），修复方案与 33 例 verifier 齐全。

## 目录结构

```
TASK.md                题面：三条契约缺陷、端点契约、判分口径
trajectory.md          3 轮客户反馈轨迹（列表 → 幂等 → 409 冲突）
api/                   后端初始 workspace（FastAPI + SQLAlchemy 2 + asyncpg + alembic）
web/                   前端初始 workspace（React 18 + Vite 5 + TanStack Query）
verifier/              判分器：pytest 4 文件 24 例 + vitest 3 文件 9 例（run.sh 一键跑）
solution/              参考解补丁：api.patch + web.patch（先查后写+行锁 / If-Match / keyset）
alt/                   第二正确实现补丁：走完全不同的代码路径（ON CONFLICT / 条件 UPDATE / tuple keyset）
evidence/              六条独立验证原始输出（含退出码）+ 三类规避实现反证
EVIDENCE.md            证据说明，逐条对应 AC
SOURCES.md             依赖许可证清单（实测元数据）+ 授权声明
MANIFEST.sha256        交付文件指纹，sha256sum -c 校验
```

## 快速跑通（本机，无外网依赖）

```bash
# 前置：PostgreSQL 17.6 @127.0.0.1:5433；已 pip install -r api/requirements.txt；cd web && npm ci
bash verifier/run.sh
```

- 初始 workspace 上：期望 `11 failed, 13 passed` + `4 failed | 5 passed`
- `git apply solution/api.patch solution/web.patch` 后：期望 `24 passed` + `9 passed`
- `git apply alt/api.patch alt/web.patch` 后：期望 `24 passed` + `9 passed`

换 PostgreSQL 地址或账号：`APPROVALS_TEST_DSN=postgresql+asyncpg://user:pass@host:port/db bash verifier/run.sh`
（建库的 host / port / user / 密码 / 库名都从该 DSN 解析；装有 `psql` 时自动建库，否则跳过建库步骤）。

环境版本与已知偏差见 EVIDENCE.md §10；审计后修复记录见 SELF-CHECK.md §10。
