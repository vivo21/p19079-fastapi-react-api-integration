# 用户轨迹：接口联调三轮反馈（脱敏构建，非真实生产记录）

本文件记录这道题的来路：初始 workspace 已经是一个能用的版本，缺陷是在三轮真实使用反馈里逐步暴露的。每一轮只描述用户当场说了什么、当场要修什么，不提前透露后两轮的内容。初始 workspace 对应第 1 轮结束时的状态。

## 第 1 轮 · 列表要能翻页、能按状态筛选

> 运营：「列表能翻，状态能筛，就是翻到第三页的时候第一页那条又冒出来了，还有一条从头到尾没见过。」

当场现象：列表正常渲染，`status` 筛选生效，「加载更多」能继续翻页，翻页参数用 `cursor` 传，界面不看 `cursor` 内容。当时的实现把 `cursor` 存成偏移量，翻页途中一旦有人新建审批单，后面的行整体后移，就会重复一条、漏一条。

第 1 轮结束时的状态 = 本包的初始 workspace：`GET /api/v1/approvals` 支持 `status` / `cursor` / `limit`，返回 `items` 与 `next_cursor`；`cursor` 是 `off:<偏移>` 形态，绑定不了排序，也没有 `ordering` 字段。筛选、加载更多、表单校验都可用。

## 第 2 轮 · 双击同意只该留一条决策

> 运营：「我双击了同意，审批单只有一条决策，但系统给了两个决策号，出账对不上。」
> 后端：「前端每次请求都换新请求号，我这边没法去重。」

当场现象：决策接口接受 `POST /api/v1/approvals/{id}/decision`，决策成功、列表会刷新；但没有任何幂等约定——头里没带键，库里 `decision_keys` 表存在却没有唯一约束，也没有「同键重放返回首次结果」的行为。连点两次落两条记录、两个 `decision_id`。

第 2 轮结束时的状态：接口能建决策，`decision_keys` 表建出来了但约束与重放逻辑都缺；前端提交决策不带幂等键。对应 verifier 里 `test_decision_*` 的四处失败。

## 第 3 轮 · 版本冲突要拦下来，还得让前端看得见

> 运营：「同事刚改过优先级，我点同意，我的旧数据把他改动盖了，界面一点提示都没有。」
> 前端：「我不知道服务端现在是第几版，冲突了也不知道该重新拉哪一份。」

当场现象：`PATCH /api/v1/approvals/{id}` 能改 `priority` 与 `note`，字段校验和 404 都在；但没有任何版本校验——请求不带 `If-Match`，服务端不比对 `version`，冲突既不拒绝也不回 `current_version`，前端遇到非 2xx 只会弹通用报错，不会重新拉列表。

第 3 轮的要求（即本单的完整验收口径）：`If-Match` 必填、版本不符 409 且带 `current_version`、前端冲突后恰好重取一次列表并显示「版本已更新」。

## 三轮留下的坑，为什么各自要这样修

| 反馈 | 直接原因 | 修法 | 会被哪条 verifier 用例拦住不正确的做法 |
|---|---|---|---|
| 翻页重复漏单 | 偏移量游标对插入不稳定 | keyset：按 `(created_at, id)` 倒序比较，cursor 内带筛选上下文 | `test_cursor_no_duplicates_under_concurrent_insert`、`test_cursor_bound_to_filter_context`、`test_list_response_declares_ordering` |
| 双击两条决策 | 无幂等键、无唯一约束、无重放 | 键必填 + `decision_keys` 唯一约束 + 同键返回首次结果 | `test_decision_requires_idempotency_key`、`test_decision_idempotent_same_key`、`test_decision_replay_returns_same_decision_id`、`test_decision_same_key_other_target_409` |
| 旧数据覆盖改动 | 无版本校验、冲突不告知前端 | `If-Match` 比对 + 409 带 `current_version` + 前端重取 | `test_update_requires_if_match`、`test_update_version_mismatch_409`、`test_update_409_body_has_current_version`，前端 `DecisionForm.conflict.spec.tsx` 两例 |
