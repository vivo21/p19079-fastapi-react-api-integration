# 任务：审批台前后端接口联调（游标翻页 / 决策幂等 / 版本冲突）

## 一、背景

`approvals` 审批台已在内部跑了一个季度：左侧列表（按状态筛选、翻页），右侧详情与决策表单（同意 / 驳回 / 改优先级）。运营投诉三件事：

1. 「翻页翻到第三页，第一页那条又出现了一次，而且有一条从没出现过。」——列表翻页在有人新建审批单的当口会重复和漏单。
2. 「我双击了同意，审批单只有一条决策记录，但系统给了两个决策号，后面出账对不上。」——决策接口没有幂等保护，重试与连点各生成一条。
3. 「同事刚改过优先级，我点同意，我的旧数据把他的改动盖掉了，界面上没有任何提示。」——更新不校验版本，也不告诉前端现在是第几版。

现有实现能跑、界面能用、老功能都在，问题全在前后端对同一份接口契约的理解偏差上。本单要在这套既有工程里把三处契约补齐，**不得破坏已有的筛选、翻页、表单校验和成功后的列表刷新**。

## 二、要改的三处契约

### C1 列表游标：从偏移量改成键集游标

`GET /api/v1/approvals`，参数 `status`（可选：`pending` / `approved` / `rejected`）、`cursor`（可选，不透明字符串）、`limit`（默认 20，上限 100）。

响应必须是：

```
{
  "items": [...],
  "next_cursor": "..." | null,
  "ordering": "created_at_desc,id_desc"
}
```

要求：

- `ordering` 字段必须回显排序规则，值为字符串 `created_at_desc,id_desc`：按 `created_at` 倒序，同一时刻按 `id` 倒序。前端依赖这个字段判断游标语义。
- `next_cursor` 不透明（前端不解析、不构造），且必须绑定它产生的筛选上下文：把 `status=pending` 产生的 cursor 拿到 `status=approved` 的请求里用，必须返回 400，错误码 `cursor_context_mismatch`。
- 翻页途中有人新建审批单，已翻过的行不许重复出现，种子数据里的 60 条必须一条不漏（新出现的行不算重复）。
- 种子数据里有 7 条 `created_at` 完全相同，用来检验 `id_desc` 这一级排序；游标必须能安全跨过它们。

### C2 决策接口：必须认 Idempotency-Key

`POST /api/v1/approvals/{approval_id}/decision`，请求体 `{"decision": "approved" | "rejected", "comment": "..."}`。

要求：

- 请求头 `Idempotency-Key` 必填，缺失返回 422。
- 同一个键重复请求（连点、超时重试）只产生一条决策记录，且重放响应与首次响应携带同一个 `decision_id`。
- 同一个键换到别的审批单上用，返回 409，错误码 `idempotency_key_reused`。
- 不同的键各自产生一条决策，互不影响。
- `approval_id` 不存在返回 404。

### C3 更新接口：必须带 If-Match 并把冲突告诉前端

`PATCH /api/v1/approvals/{approval_id}`，请求体 `{"priority": 1-9, "note": "..."}`（二者皆可省略，但至少一个）。

要求：

- 请求头 `If-Match` 必填（值为客户端手上的 `version`），缺失返回 422。
- 版本与服务端当前 `version` 不符：返回 409，响应体必须含 `error`（值 `version_conflict`）与 `current_version`（服务端当前版本号），并拒绝写入。
- 版本相符：200，`version` 加 1。
- 字段非法返回 422；`approval_id` 不存在返回 404。

### C4 前端（web/）要跟上新契约

- 提交决策必须带 `Idempotency-Key`；同一次提交意图内（连点、重试）复用同一个键，不许每个请求现造一个。
- 按钮在处理中重复点击只发一次请求。
- 更新请求必须带 `If-Match`；收到 409 时必须重新拉取列表（恰好一次），并把冲突文案显示为「版本已更新」。
- 已有的列表渲染、状态筛选、加载更多、422 字段错误展示、决策成功后的列表刷新，全部保持可用。

## 三、给定的接口契约

`api/openapi.yaml` 是本单的唯一契约来源，字段名、错误码、状态码以它为准。响应必须与契约一致，契约里声明的请求头参数必须出现在框架自动生成的 OpenAPI 文档中。

## 四、环境与启动

- 后端：Python 3.13，FastAPI + SQLAlchemy 2 + asyncpg + Alembic；数据库 PostgreSQL（17.6 实测，16 及以后可用），库名 `approvals_test`，`alembic upgrade head` 建表。
- 前端：Node 22，React 18 + Vite + TypeScript + TanStack Query。
- 起服务：后端 8010，前端 5180，代理 `/api` 到后端。无外网调用、无真实企业数据。
- 种子数据固定 `SEED=20261222`：3 个申请人、60 条审批单，其中 7 条 `created_at` 完全相同。

## 五、验收方式

`bash verifier/run.sh`（默认对着初始 workspace 跑）会执行后端 24 例 pytest 与前端 9 例 vitest。打上参考解补丁后同一命令必须 24 passed、9 passed。 verifier 之外不看别的。
