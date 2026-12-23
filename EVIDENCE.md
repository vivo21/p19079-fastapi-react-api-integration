# EVIDENCE.md — 独立验证证据（p19079）

> 本机环境：Windows 10（zh-CN）；Python 3.13.14；Node v22.23.4（npm 10.9.9）；
> PostgreSQL 17.6 on x86_64-windows；见 `evidence/versions.txt`。
> 所有命令均在项目根目录（`p19079-fastapi-react-api-integration/`）执行，
> 输出存原始，未加工。

---

## 1. 基线（初始 workspace）

```
$ python -m pytest -q   # 工作区 = 初始 workspace（未套任何补丁）
```

`verifier/tests/test_cursor_contract.py` 8 例 + `test_decision_idempotency.py` 7 例 +
`test_etag_conflict.py` 6 例 + `test_openapi_schema_matches.py` 3 例：

```
11 failed, 13 passed in 1.25s
exit=1
```

失败 11 例（按文件分布）：

- cursor 3 例：ordering 声明缺失 / 并发插入翻页重复 / 跨筛选复用游标未拦
- decision_idempotency 4 例：缺 Idempotency-Key 未拒 / 同键两次落两行 / 重放 decision_id 不同 / 跨目标同键未拒
- etag 3 例：缺 If-Match 未拒 / 版本不符未 409 / 409 无 current_version
- openapi_schema_matches 1 例：框架自动生成的 OpenAPI 未声明两个必填头

通过 13 例：全部是回归护栏（本来就能用的翻页/决策/更新路径）。

```
$ npx vitest run   # 工作区 = 初始 workspace
```

```
Tests  4 failed | 5 passed (9)
exit=1
```

失败 4 例（正是设计的 4 例）：
- DecisionSubmit 2：连点两次只发一次 / 失败后重试必须复用同一把键
- VersionConflict 2：保存必须带 If-Match / 收到 409 重新拉列表并提示

通过 5 例：列表渲染、status 筛选、加载更多、422 展示、决策成功后刷新列表。

原始输出见 `evidence/1_baseline_pytest.txt`、`evidence/1_baseline_vitest.txt`。

---

## 2. 参考解（solution/）

```
$ git apply solution/api.patch solution/web.patch
$ python -m pytest -q
24 passed in 1.07s
exit=0

$ npx vitest run
Tests  9 passed (9)
exit=0

$ npm run build   # tsc -b && vite build，0 个 TS 错误
✓ built in 806ms
exit=0
```

原始输出见 `evidence/2_solution_pytest.txt`、`evidence/2_solution_vitest.txt`、
`evidence/9_build_types.txt`（基线与 alt 的构建输出同文件）。

---

## 3. 幂等反证（AC4：不完整实现必须拦下）

在参考解基础上，去掉 `decision_keys.idem_key` 唯一约束，
以及 `create_decision` 里的先查后写逻辑（改为只落记录不去重）：

```
$ python -m pytest tests/test_decision_idempotency.py -q
3 failed, 4 passed
exit=1
```

三条核心用例全部失败：

- `test_decision_idempotent_same_key`：同键两次请求落库 2 行
- `test_decision_replay_returns_same_decision_id`：重放换了 decision_id
- `test_decision_same_key_other_target_409`：同键跨目标未拒（返回 200）

原始输出见 `evidence/3_idempotency_negative.txt`（含失败详情与行号）。

回退反例修改后 7 例全过，证明拦截来自被测实现而不是夹具。

---

## 4. 并发游标（AC4：翻页途中并发插入）

```
$ python -m pytest verifier/tests/test_cursor_contract.py -q -k concurrent_insert
1 passed, 7 deselected
exit=0
```

翻页途中新建一条更靠前的审批单，翻完全部 4 页后，
种子 60 个 id 无重复且全部出现（`seed_hits` 去重数等于原数）。

同一文件里的 `test_equal_created_at_rows_all_pageable` 另做全序断言：60 条依次等于
`ap-0060..ap-0008` 再接并列的 `ap-0007..ap-0001`，锁住 `created_at desc, id desc`
（并列时间戳按 id 倒序）。

原始输出见 `evidence/4_concurrent_cursor.txt`。

---

## 5. 前端双层（AC3）

`evidence/2_solution_vitest.txt` 含完整 9 例输出。双击提交用例断言：

- `getCallLog().decisionPosts` 长度为 1（fetch 只调 1 次）

409 冲突用例断言：

- 界面出现「版本已更新」文案
- `getCallLog().listGets` 恰好 +1（契约要求冲突后只重取一次列表，断言为 `toBe(before + 1)`）

---

## 6. 契约与自检（AC2）

```
$ python -m pytest verifier/tests/test_openapi_schema_matches.py -q
3 passed in 0.30s
exit=0
```

三例：列表端点声明两个必填头 / 决策端点声明 Idempotency-Key / 两个响应体 schema 与 openapi.yaml 一致。

`sha256sum -c MANIFEST.sha256` 全 OK，见 MANIFEST.sha256。

原始输出见 `evidence/6_openapi_contract.txt`。

---

## 7. 第二正确实现（alt/）

```
$ git apply alt/api.patch alt/web.patch
$ python -m pytest -q
24 passed
exit=0

$ npx vitest run
Tests  9 passed (9)
exit=0

$ npm run build
✓ built in 802ms
exit=0
```

alt 与参考解走完全不同的代码路径：
- 游标：`(created_at, id) < (?,?)` tuple 行值比较，不是 `or_` 展开；
  编码为 `alt2:` + base64url("<epoch_us>|<id>|<status>")，不是 JSON
- 幂等：`INSERT ... ON CONFLICT DO NOTHING` 抢占，rowcount 判断是否首次；
  不是先查后写
- 更新：`UPDATE ... WHERE version = ?` 看 rowcount，不是先读后比对

alt 的 `DecisionForm` 去掉了未使用的 `onRefreshList` 属性声明（组件自己用
`useQueryClient` 失效查询），`npm run build` 0 个 TS 错误。

原始输出见 `evidence/7_alt_pytest.txt`、`evidence/7_alt_vitest.txt`、`evidence/9_build_types.txt`。

---

## 8. 独立启动（AC2：环境能独立启动并稳定复现）

全新空库 `approvals_boot`（不是 verifier 用的 approvals_test）上走完整启动链：

```
$ alembic upgrade head
INFO  [alembic.runtime.migration] Running upgrade  -> 0001_initial, 初始表结构：approvals / decision_keys / decisions
exit=0

$ python seed.py
seeded 60 approvals (SEED=20261222), 7 sharing one created_at
exit=0
```

随后 `python -m uvicorn app.main:app --port 8010` 启动，`GET /api/v1/approvals?limit=3`
返回 200 与真实种子数据（`ap-0060` 起倒序）。见 `evidence/8_independent_boot.txt`、
`evidence/8b_uvicorn_log.txt`。

参考解新增的 `0002_idem_unique` 迁移也在同一库上验证过：在已灌种子的 `approvals_boot`
上执行 `alembic upgrade head`，从 `0001_initial` 升到 `0002_idem_unique`，exit=0
（去重后建唯一约束，不破坏已有数据）。

启动过程发现并修复了两个真实缺陷（修复在基线代码里，不影响判分账目）：

1. `alembic.ini` 原带中文注释：zh-CN Windows 上 configparser 按 gbk 解码直接
   `UnicodeDecodeError`，迁移无法运行 → 已改纯 ASCII；
2. `seed.py` 原用包内相对导入：`python seed.py` 直接 `ImportError` → 已改绝对导入。

前端 `npm run dev -- --port 5180` 走 vite 代理 `/api → 127.0.0.1:8010`（见
`web/vite.config.ts`），联调路径为文档化说明，vitest 已用 MSW 桩覆盖同契约。

---

## 9. 三类规避实现（AC4 区分度）

每类都在参考解上打一个 diff，只破坏一处，其余正确实现照搬。
补丁与对应输出在 `evidence/evasion/` 下。

### 规避①：页码冒充游标（`evasion-1-page-cursor.patch`）

游标存页号（`pg1:` 前缀 + base64url(JSON{"p":N,"s":...}))，
每页按 `OFFSET (N-1)*limit` 重算窗口。

```
$ python -m pytest -q
1 failed, 23 passed
exit=1
```

唯一失败：`test_cursor_no_duplicates_under_concurrent_insert`
（翻页途中插入新行，已看过的行再出现）。
其余 23 例全过——这是规避实现最难被发现的地方。

### 规避②：每次请求现造 Idempotency-Key（`evasion-2-fresh-key.patch`）

每次调用时现造一个合法的随机键传给后端，格式合法、请求计数也对，
但重试换新键等于每次都是新请求。

```
$ npx vitest run
Tests  1 failed | 8 passed (9)
exit=1
```

唯一失败：`提交带 Idempotency-Key，失败后重试必须复用同一把键`。

### 规避③：遇 409 直接覆盖写（`evasion-3-overwrite-409.patch`）

收到 409 后不重取、不提示，把 version 对齐服务端 `current_version`
后直接再 PATCH 一次，旧表单就这样覆盖了同事刚改的数据。

```
$ npx vitest run
Tests  1 failed | 8 passed (9)
exit=1
```

唯一失败：`收到 409 时重新拉取列表并提示版本已更新`。

---

## 10. 版本说明（诚实记录）

提案写「pytest 8.x、vitest 3.x」，实测环境实际为：

| 工具 | 提案预估 | 实测 |
|---|---|---|
| pytest | 8.x | **9.2.0** |
| vitest | 3.x | **2.1.8** |
| Python | 3.13.14 | 3.13.14 ✓ |
| Node | 22.23.4 | v22.23.4 ✓ |
| PostgreSQL | 17.6 | 17.6 ✓ |

`requirements.txt` 与 `package.json` 均锁实测版本，不锁提案预估版本。

放行前审计补修一项：`web/package.json` 的 devDependencies 补了三个类型声明
`@types/react@18.3.33`、`@types/react-dom@18.3.7`、`@types/node@22.20.8`（均 MIT，
读自 node_modules 元数据，已列入 `SOURCES.md`）。补之前 `npm run build`（`tsc -b`）
在基线与两套解上都是 62 个 TS 错；补之后三棵树 `npm run build` 全部 0 错，
原始输出见 `evidence/9_build_types.txt`。
