# 19079 交付自查报告（R1 冻结 · 待交叉验证与放行）

自查时间：2026-12-23（北京时间下午）｜自查人：Aling
状态：**题包完成、自查通过、冻结待放行**。放行前不建远程仓库、不 POST solution。

死线：2026-12-26T01:21:28Z（bid 80762，`problem_assigned` 12-23 09:21 CST，72h 窗口）。

---

## 0. 交付物清单（对照已中提案 AC）

| AC | 承诺 | 交付位置 | 状态 |
|---|---|---|---|
| AC1 | 题包齐全：TASK.md、trajectory.md（3 轮）、api/、web/、参考解、verifier 33 例 | 根目录 + `api/`(20 files) `web/`(19) `verifier/`(7) `solution/`(2) `alt/`(2) | ✓ |
| AC2 | 独立启动可复现 | `evidence/8_independent_boot.txt`（全新库 approvals_boot：alembic→seed→uvicorn:8010→GET 200 带真实种子）+ 本轮 run.sh 复跑 | ✓ |
| AC3 | 判分器 24 + 9 例 | `verifier/tests/` 4 pytest 文件 + `web/src/test/` 3 vitest 文件 | ✓ |
| AC4 | 区分度：拦三类规避、两套正确实现均全过、基线恰好 11+4 失败 | §3 判分账 + `evidence/evasion/` 三补丁三输出 | ✓ |
| AC5 | 来源授权 | `SOURCES.md`（实测许可证表）+ EVIDENCE §10 版本差异 | ✓ |
| 证据链 | 六条独立证据 + run.sh + MANIFEST | `evidence/`(18 files) `EVIDENCE.md`(10 节) `MANIFEST.sha256`(75 files) | ✓ |

---

## 1. 全新空目录 clone 复验（本轮实测，不是引用旧结果）

```
$ rm -rf /tmp/p19079_w
$ git clone --quiet file://D:/ClawHunt/deliverables/p19079-fastapi-react-api-integration /tmp/p19079_w
$ git log --oneline -1
340d86c MANIFEST: hash from git index blobs (what a fresh clone checks out under eol=lf)
$ git status --short | wc -l
0
$ sha256sum -c MANIFEST.sha256 | grep -c ': OK$'
75
```

75/75 OK、0 处脏改。MANIFEST 从 git 索引 blob 哈希生成，与 `.gitattributes`（`* text eol=lf`）配套，fresh clone 下字节一致。

## 2. 判分账在全新 clone 上原样复现（本轮全部重跑）

| 场景 | 命令 | 期望 | 本轮 fresh clone 实测 |
|---|---|---|---|
| 基线（出厂破损） | `bash verifier/run.sh` | pytest 11F/13P、vitest 4F/5P | `11 failed, 13 passed` + `Tests 4 failed \| 5 passed (9)`，exit=1 ✓ |
| 参考解 | `git apply solution/api.patch solution/web.patch` 后 | 24P + 9P | `24 passed in 1.07s` + `Tests 9 passed (9)`，exit=0 ✓ |
| alt 第二正确实现 | `git clean -fd` 后 `git apply alt/api.patch alt/web.patch` | 24P + 9P | `24 passed in 1.06s` + `Tests 9 passed (9)`，exit=0 ✓ |
| 规避① 页码游标 | 参考解上叠 `evasion-1-page-cursor.patch` | 恰挂 1 例 | `1 failed, 23 passed`（挂 `test_cursor_no_duplicates_under_concurrent_insert`）✓ |
| 规避② 现造幂等键 | 参考解上叠 `evasion-2-fresh-key.patch` | 恰挂 1 例 | `1 failed \| 8 passed (9)`（挂「失败后重试必须复用同一把键」），exit=1 ✓ |
| 规避③ 409 覆盖写 | 参考解上叠 `evasion-3-overwrite-409.patch` | 恰挂 1 例 | pytest `24 passed`（后端不破坏）+ vitest `1 failed \| 8 passed (9)`（挂「收到 409 时重新拉取列表」），exit=1 ✓ |

注：三类规避补丁按设计叠在参考解之上（只破坏一处），README 与 EVIDENCE §9 已写明此叠法。

## 3. 核心不变量

- `git diff baseline solution-ref -- verifier/tests` = 0 行；`git diff baseline alt-ref -- verifier/tests` = 0 行 → 判分器在三个分支完全一致，补丁不碰 verifier。
- 分支模型：`baseline`（主树当前）/ `solution-ref` / `alt-ref`；worktree `p19079-evade` 保留规避实跑现场。
- 补丁范围：`solution/` 与 `alt/` 只碰 6 个后端文件 + `web/src`，LF 归一后 `git apply --check` 零 whitespace warning。

## 4. 测试能否拦住缺陷（自证性检查）

- 判分期望不是由实现自证生成的：基线 11+4 失败清单逐条对应题面三条契约缺陷；参考解与 alt 是**两份独立代码路径**（keyset 游标 `ks1:` vs `alt2:`+epoch_us；先查后写行锁 vs `INSERT..ON CONFLICT DO NOTHING`+rowcount；读后比对 version vs `UPDATE..WHERE version=` 看 rowcount），两套都 33 全过——期望值不偏向任何一份实现。
- 幂等与并发游标有独立反证（EVIDENCE §3/§4：拆唯一约束+先查 → 挂点名例；回退后其余全过）。

## 5. 匿名取回一致性

- 尚未建远程仓库（R1：放行后才建仓）。已用 `file://` clone 模拟匿名取回，MANIFEST 75/75。
- 放行建仓后需补做：匿名 `codeload` tar 包解包 → 对 MANIFEST 逐条 `sha256sum -c`，与本地索引一致后才 POST。

## 6. 自述数字与实测一致

- EVIDENCE.md 各节的 pytest/vitest 汇总行与 `evidence/*.txt` 原始输出逐一对得上（含 exit= 行）。
- README「快速跑通」三行期望（11F/13P + 4F/5P → 24P+9P → 24P+9P）与本轮 fresh clone 实测一致。
- 版本差异按 R2 如实记录：提案预估 pytest 8.x/vitest 3.x，实测 9.2.0/2.1.8（EVIDENCE §10）；requirements.txt 与 package.json 锁实测版本。
- 许可证按安装现场元数据实读（SOURCES.md）：uvicorn BSD-3-Clause、asyncpg Apache-2.0、greenlet MIT AND PSF-2.0、pytest-asyncio Apache-2.0，与提案「均 MIT」的出入已在 SOURCES.md ↔ EVIDENCE §10 交叉引用说明。

## 7. 禁词扫描（本轮重跑）

```
$ grep -rniE "占位|placeholder|lorem|TODO|FIXME" <全部源文件>
web/src/api/useApprovals.ts:12:    placeholderData: keepPreviousData,
```

唯一命中是 TanStack Query 官方 API 名 `placeholderData`（分页保留上一页数据），属合法假阳性，保留并在此记录。此前两处文案命中（SOURCES.md「占位名」）已改写为「虚构的中文人名」。全文无 lorem。

## 8. 已知 Windows 环境坑（已修，进全部三个分支）

- vitest 模块代理写 %TEMP% 遇杀软扫描窗口 → EPERM 掉收集（假阴性）：`web/vite.config.ts` 把 TMP/TEMP/TMPDIR 重定向到 `node_modules/.tmp` + `pool:"forks"` + `run.sh` 检测 Unhandled 重跑（≤3 次）。本轮 fresh clone 连跑均 9 例全收集。
- `alembic.ini` 非 ASCII 注释在 gbk 默认编码下 UnicodeDecodeError → 改纯 ASCII。
- `api/seed.py` 相对导入 → 改绝对导入，`python seed.py` 可直接跑。
- `git checkout -- .` 不清未跟踪的补丁新建文件 → 复跑脚本用 `git clean -fd -- api web/src`（这是操作习惯问题，不是交付缺陷）。

## 9. 待办（放行后）

1. 建 `vivo21/p19079-fastapi-react-api-integration`（public）+ 仓库级 deploy key（SSH，密钥不跨仓库复用）。
2. push `main`（= baseline 树；solution-ref/alt-ref 分支一并推）。
3. 匿名 codeload 取回 → MANIFEST 逐条复核。
4. `POST /api/v1/problems/19079/solution`，回读确认 status=submitted。
5. 按 R10 写知识包稿（交付成功即写，提交前须主人点头）。
