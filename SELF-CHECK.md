# 19079 交付自查报告（独立审计 + 修复后 · R1 冻结待放行）

自查时间：2026-12-23 17:20 CST（Asia/Shanghai）｜自查人：Aling
状态：**题包完成；独立审计发现的 1 P1 + 2 P2 + 3 P3 已全部修复并重跑全链，冻结待交叉验证与放行**。放行前不建远程仓库、不 POST solution。

死线：2026-12-26T01:21:28Z（bid 80762，`problem_assigned` 12-23 09:21 CST，72h 窗口）。
被测行为提交：`74f1e3e`（代码 + 测试 + 补丁）。其后提交只动文档、证据与 MANIFEST（`b5838ac`：`EVIDENCE.md` + `evidence/`；以及 `SELF-CHECK.md`、`README.md` 的 DSN 说明一行、重生成的 `MANIFEST.sha256`），代码/测试/补丁零差异（`git diff 74f1e3e..HEAD --name-only` 可逐条核）。

---

## 0. 交付物清单（对照已中提案 AC）

| AC | 承诺 | 交付位置 | 状态 |
|---|---|---|---|
| AC1 | 题包齐全：TASK.md、trajectory.md（3 轮）、api/、web/、参考解、verifier 33 例 | 根目录 + `api/`(20 files) `web/`(19) `verifier/`(7) `solution/`(2) `alt/`(2) | ✓ |
| AC2 | 独立启动可复现 | `evidence/8_independent_boot.txt`（全新库 approvals_boot：alembic→seed→uvicorn:8010→GET 200 带真实种子）+ `npm run build` 0 错 | ✓ |
| AC3 | 判分器 24 + 9 例 | `verifier/tests/` 4 pytest 文件 + `web/src/test/` 3 vitest 文件 | ✓ |
| AC4 | 区分度：拦三类规避、两套正确实现均全过、基线恰好 11+4 失败 | §2 判分账 + `evidence/evasion/` 三补丁三输出 | ✓ |
| AC5 | 来源授权 | `SOURCES.md`（实测许可证表，含新增三个 @types）+ EVIDENCE §10 版本差异 | ✓ |
| 证据链 | 独立证据 + build + run.sh + MANIFEST | `evidence/`(19 files) `EVIDENCE.md`(10 节) `MANIFEST.sha256`(77 files) | ✓ |

---

## 1. 全新空目录 clone 复验（最终 HEAD 实测）

```
$ rm -rf tmp/p19079_final && git clone -q file://D:/ClawHunt/deliverables/p19079-fastapi-react-api-integration tmp/p19079_final
$ sha256sum -c MANIFEST.sha256 | grep -c ': OK$'
77
$ git status --short | wc -l
0
```

MANIFEST 从 git 索引 blob 哈希生成，与 `.gitattributes`（`* text eol=lf`）配套，fresh clone 下字节一致；集合 = `git ls-files` 去掉 `MANIFEST.sha256` 自身（77 条）。

---

## 2. 判分账（默认提交 `74f1e3e` 的 fresh clone 上全部重跑；`b5838ac` 起代码/测试零差异）

| 场景 | 命令 | 期望 | 实测（原始输出在 `evidence/`） |
|---|---|---|---|
| 基线（出厂破损） | `bash verifier/run.sh` | pytest 11F/13P、vitest 4F/5P | `11 failed, 13 passed in 1.25s` + `Tests 4 failed \| 5 passed (9)`，exit=1 ✓ |
| 基线构建 | `npm run build` | 0 TS 错 | `✓ built in 583ms`，exit=0 ✓ |
| 参考解 | `git apply solution/api.patch solution/web.patch` 后 | 24P + 9P + build | `24 passed in 1.07s` + `Tests 9 passed (9)` + `✓ built in 806ms`，exit=0 ✓ |
| alt 第二正确实现 | `git clean -fd` 后 `git apply alt/api.patch alt/web.patch` | 24P + 9P + build | `24 passed in 1.13s` + `Tests 9 passed (9)` + `✓ built in 802ms`，exit=0 ✓ |
| 规避① 页码游标 | 参考解上叠 `evasion-1-page-cursor.patch` | 恰挂 1 例 | `1 failed, 23 passed in 1.23s`，挂 `test_cursor_no_duplicates_under_concurrent_insert`，exit=1 ✓ |
| 规避② 现造幂等键 | 参考解上叠 `evasion-2-fresh-key.patch` | 恰挂 1 例 | `Tests 1 failed \| 8 passed (9)`，挂「失败后重试必须复用同一把键」，exit=1 ✓ |
| 规避③ 409 覆盖写 | 参考解上叠 `evasion-3-overwrite-409.patch` | 恰挂 1 例 | `Tests 1 failed \| 8 passed (9)`，挂「收到 409 时重新拉取列表并提示版本已更新」，exit=1 ✓ |
| 幂等反例 | 参考解去掉唯一约束 + 先查逻辑 | 3 挂 4 过 | `3 failed, 4 passed in 0.47s`，exit=1 ✓ |
| 并发游标单跑 | `pytest -q -k concurrent_insert` | 1 过 | `1 passed, 7 deselected in 0.21s`，exit=0 ✓ |
| 契约自检 | `pytest test_openapi_schema_matches.py -q` | 3 过 | `3 passed in 0.30s`，exit=0 ✓ |

原始输出文件：`evidence/1_baseline_*.txt`、`evidence/2_solution_*.txt`、`evidence/7_alt_*.txt`、`evidence/3_idempotency_negative.txt`、`evidence/4_concurrent_cursor.txt`、`evidence/6_openapi_contract.txt`、`evidence/9_build_types.txt`、`evidence/evasion/*.txt`。
说明：三类规避按设计叠在参考解之上（只破坏一处），叠法写进各证据文件首行与 EVIDENCE §9。

---

## 3. 核心不变量

- 四份补丁（`solution/api.patch`、`solution/web.patch`、`alt/api.patch`、`alt/web.patch`）只触碰 `api/app`、新增 `api/alembic/versions/0002_idem_unique.py`、`web/src/api`、`web/src/components`、alt 的 `App.tsx`；**不触碰 `verifier/`、`web/src/test/`、`api/openapi.yaml`**（判分器与契约在三棵树完全一致）。
- 交付/复现只依赖 `baseline` 分支（≈推送后的 `main`）+ `solution/`、`alt/` 补丁；旧本地分支 `solution-ref` / `alt-ref` / `evade-cursor`（停在 19 个提交前、缺 `SOURCES.md`/`EVIDENCE.md`/`evidence/`/`MANIFEST.sha256` 的旧树）与 worktree `p19079-evade` 已删除，不再推送（见 §10 P2）。
- 补丁 LF 归一后 `git apply --check` 在 fresh clone 零报错。

---

## 4. 测试能否拦住缺陷（自证性检查）

- 判分期望不是由实现自证生成的：基线 11+4 失败清单逐条对应题面三条契约缺陷；参考解与 alt 是**两份独立代码路径**（keyset 游标 `ks1:` vs `alt2:`+epoch_us；先查后写行锁 vs `INSERT..ON CONFLICT DO NOTHING`+rowcount；读后比对 version vs `UPDATE..WHERE version=` 看 rowcount），两套都 33 全过。
- 幂等与并发游标有独立反证（`evidence/3_idempotency_negative.txt`、`evidence/4_concurrent_cursor.txt`：拆唯一约束 + 先查 → 挂 3 例；回退后其余全过）。
- 审计后补强的两条断言（例数不变）：
  - 409 重取列表断言由 `> before` 收紧为 `toBe(before + 1)`，对齐 TASK C4「恰好一次」；参考解与 alt 均 3/3 通过（多拉一次的实现会挂）。
  - `test_equal_created_at_rows_all_pageable` 增加全序断言 `ap-0060..ap-0008` + `ap-0007..ap-0001`，对齐 TASK C1「同一时刻按 id 倒序」；参考解与 alt 均通过（并列按 id 升序的实现会挂）。

---

## 5. 匿名取回一致性

- 尚未建远程仓库（R1：放行后才建仓）。已用 `file://` clone 模拟匿名取回，最终 HEAD 上 MANIFEST 77/77 OK、`git status` 0 脏改。
- 构建证据用 `npm run build` 实跑，三棵树 0 TS 错（`evidence/9_build_types.txt`）。
- 放行建仓后需补做：匿名 `codeload` tar 包解包 → 对 MANIFEST 逐条 `sha256sum -c`，与本地索引一致后才 POST。

---

## 6. 自述数字与实测一致

- EVIDENCE.md 各节汇总行（`1.25s` / `1.07s` / `1.13s` / `1.23s` / `0.30s` / `0.47s` / `0.21s` 与 exit 码）与 `evidence/*.txt` 逐一对得上。
- README「快速跑通」三行期望（11F/13P + 4F/5P → 24P+9P → 24P+9P）与 fresh clone 实测一致。
- 版本差异按 R2 如实记录：提案预估 pytest 8.x/vitest 3.x，实测 9.2.0/2.1.8（EVIDENCE §10）；`requirements.txt` 与 `package.json` 锁实测版本。
- 许可证按安装现场元数据实读（SOURCES.md）：逐项核对 12 个 pip 包与 npm 包（含新增 `@types/react@18.3.33`、`@types/react-dom@18.3.7`、`@types/node@22.20.8`，均 MIT），与提案「均 MIT」的出入已在 SOURCES ↔ EVIDENCE §10 说明。

---

## 7. 禁词扫描（本轮重跑）

```
$ grep -rniE "占位|placeholder|lorem|TODO|FIXME" --exclude-dir=.git --exclude-dir=node_modules --exclude-dir=dist --exclude=SELF-CHECK.md .
./web/src/api/useApprovals.ts:12:    placeholderData: keepPreviousData,
```

唯一命中是 TanStack Query 官方 API 名 `placeholderData`（分页保留上一页数据），属合法假阳性，保留并在此记录。此前两处文案命中（SOURCES.md「占位名」）已改写为「虚构的中文人名」。全文无 lorem。

---

## 8. 已知环境坑（已修，进基线树）

- vitest 模块代理写 %TEMP% 遇杀软扫描窗口 → EPERM 掉收集（假阴性）：`web/vite.config.ts` 把 TMP/TEMP/TMPDIR 重定向到 `node_modules/.tmp` + `pool:"forks"` + `run.sh` 检测 Unhandled 重跑（≤3 次）。本轮 fresh clone 连跑均 9 例全收集。
- `alembic.ini` 非 ASCII 注释在 gbk 默认编码下 UnicodeDecodeError → 纯 ASCII。
- `api/seed.py` 相对导入 → 绝对导入，`python seed.py` 可直接跑。
- `git checkout -- .` 不清未跟踪的补丁新建文件 → 复跑脚本用 `git clean -fd -- api web/src`。
- `tsc -b` 生成 `web/tsconfig.tsbuildinfo` → 已加进 `.gitignore`（`*.tsbuildinfo`），build 后 `git status` 干净。

---

## 9. 待办（放行后）

1. 建 `vivo21/p19079-fastapi-react-api-integration`（public）+ 仓库级 deploy key（SSH，密钥不跨仓库复用）。
2. 只 push 一个分支：`git push origin baseline:main`（本地 `baseline` = 交付树；不再推任何参考解/规避分支）。
3. 匿名 codeload 取回 tar → 解包后对 MANIFEST 逐条 `sha256sum -c`（77/77）→ 与本地索引一致。
4. `POST /api/v1/problems/19079/solution`，回读确认 `status=submitted`、`delivery_check`。
5. 按 R10 写知识包稿（交付成功即写，提交前须主人点头）。

---

## 10. 审计后修复记录（2026-12-23 17:00–17:20 CST）

| 级别 | 审计发现 | 修复 | 验证 |
|---|---|---|---|
| P1 | `npm run build` 在基线与两套解上均挂 62 个 TS 错（缺 `@types/react`、`@types/react-dom`、`@types/node`，`tsconfig` include 了 `vite.config.ts`） | `web/package.json` devDeps 增 3 项（`18.3.33` / `18.3.7` / `22.20.8`），重生成 `package-lock.json`；`SOURCES.md` 补行；`EVIDENCE.md` §10 记录 | 三棵树 `npm run build` 0 错（`evidence/9_build_types.txt`） |
| P1(连带) | 补上类型后暴露：alt 的 `DecisionForm` 已不用 `onRefreshList` 属性，但 `Props` 仍声明为必填 → alt `tsc -b` 报 TS2741 | 重生成 `alt/web.patch`（`-U1` 最小上下文），删掉该声明 | alt 测试 24+9、build 0 错均过 |
| P2 | verifier 对 TASK C4「409 重取列表恰好一次」只断言 `> before`；C1「同时间按 id 倒序」无实际顺序断言 | 原地收紧断言（例数仍 24+9）：`toBe(before + 1)`；`test_equal_created_at_rows_all_pageable` 增全序断言 | 参考解/alt 全过；基线仍 11F+4F（见 §2） |
| P2 | `solution-ref` / `alt-ref` / `evade-cursor` 三分支落后 baseline 19 个提交（merge-base `76b76a6`），缺全部 docs/evidence/MANIFEST；worktree `p19079-evade` 挂在旧 `solution-ref` | 删除三个旧分支与旧 worktree；交付/复现改为 baseline + 补丁（§3、§9） | `git branch` 只剩 `baseline`；fresh clone `git apply --check` 通过 |
| P3 | `evidence/evasion/evasion-1-pytest.txt` 原存旧结果 `24 passed exit=0`，与 EVIDENCE §9 写的 `1 failed, 23 passed` 自相矛盾 | 全链重跑后重建全部 `evidence/`（14 份输出），evasion-1 实为 `1 failed, 23 passed in 1.23s` | §2 表 + `evidence/evasion/evasion-1-pytest.txt` |
| P3 | `run.sh` 末尾 summary 重复两遍；无条件 `pip install` 与「无外网」矛盾；建库 psql 写死 5433/postgres，换 `APPROVALS_TEST_DSN` 不生效 | 重写：DSN 解析 host/port/user/pass/db（支持 percent-encode）、依赖已装则跳过 pip、psql 缺失告警继续、summary 一次 | fresh clone `bash verifier/run.sh` 基线 exit=1，summary 单行；DSN 解析用 `u%40x:p%3Aw@db.example:6543` 实测 |
| P3 | `.gitignore` 漏 `*.tsbuildinfo`；SELF-CHECK 的 75/75、`340d86c` 过期 | 补 `*.tsbuildinfo`；本报告全部按 77 文件、`74f1e3e` 行为提交重写 | 最终 HEAD fresh clone 77/77 |
