/** MSW handlers：模拟「修好之后」的后端。
 *
 * 设计原则：前端测试只考前端——桩会记录每次请求的头与次数，断言看的是
 * 前端发没发对；头本身强制性（缺键 422）由后端 verifier 判，不在这里重复。
 * 桩放行一切请求，但对 Idempotency-Key 复用返回同一个 decision_id、
 * 对 If-Match 按 current_version 判定 409，行为与参考解一致。
 */
import { http, HttpResponse } from "msw";
import { seedApprovals } from "./fixtures";

export const PAGE_SIZE = 3;

export interface CallLog {
  listGets: number;
  decisionPosts: { key: string | null }[];
  patchCalls: { ifMatch: string | null }[];
}

export function newCallLog(): CallLog {
  return { listGets: 0, decisionPosts: [], patchCalls: [] };
}

let log = newCallLog();

export function resetCallLog() {
  log = newCallLog();
}

export function getCallLog(): CallLog {
  return log;
}

/** 测试可临时让 PATCH 返回 409/422、让下一次决策请求 500。 */
export const behaviour = {
  patchStatus: 200 as number,
  patchBody: null as Record<string, unknown> | null,
  decisionFailureQueue: [] as number[],
};

export function setPatchConflict(currentVersion: number) {
  behaviour.patchStatus = 409;
  behaviour.patchBody = { error: "version_conflict", current_version: currentVersion };
}

export function setPatchUnprocessable(message: string) {
  behaviour.patchStatus = 422;
  behaviour.patchBody = { message, detail: [{ loc: ["body", "priority"], msg: "ensure_value_is_in_range" }] };
}

/** 让接下来的 n 次决策请求返回 500（测「失败重试必须复用同一把键」）。 */
export function queueDecisionFailureOnce() {
  behaviour.decisionFailureQueue.push(500);
}

export function resetBehaviour() {
  behaviour.patchStatus = 200;
  behaviour.patchBody = null;
  behaviour.decisionFailureQueue = [];
}

/** 桩端的幂等记忆：同键重放返回同一 decision_id（与参考解行为一致）。 */
const decisionStore = new Map<string, { decision_id: string; approval_id: string }>();

export function resetDecisionStore() {
  decisionStore.clear();
}

export const handlers = [
  http.get("/api/v1/approvals", ({ request }) => {
    log.listGets += 1;
    const url = new URL(request.url);
    const status = url.searchParams.get("status");
    const cursor = url.searchParams.get("cursor");
    const limit = Math.min(Number(url.searchParams.get("limit") ?? "20"), PAGE_SIZE);
    const all = seedApprovals().filter((a) => !status || a.status === status);
    const offset = cursor && cursor.startsWith("off:") ? Number(cursor.slice(4)) : 0;
    const page = all.slice(offset, offset + limit);
    const next = offset + limit < all.length ? `off:${offset + limit}` : null;
    return HttpResponse.json({ items: page, next_cursor: next, ordering: "created_at_desc,id_desc" });
  }),

  http.post("/api/v1/approvals/:id/decision", async ({ request, params }) => {
    const key = request.headers.get("Idempotency-Key");
    log.decisionPosts.push({ key });
    // 队列里有失败预设：本次直接 500，用来测重试是否复用同一把键
    if (behaviour.decisionFailureQueue.length > 0) {
      const status = behaviour.decisionFailureQueue.shift()!;
      return HttpResponse.json({ message: "上游暂时不可用" }, { status });
    }
    const approvalId = String(params.id);
    // 键存在且已记过：重放，返回首次结果（服务端幂等语义）
    if (key && decisionStore.has(key)) {
      const hit = decisionStore.get(key)!;
      return HttpResponse.json({
        decision_id: hit.decision_id,
        approval_id: hit.approval_id,
        decision: "approved",
        version: 2,
      });
    }
    const result = { decision_id: `dec-${decisionStore.size + 1}`, approval_id: approvalId };
    if (key) decisionStore.set(key, result);
    return HttpResponse.json({ ...result, decision: "approved", version: 2 });
  }),

  http.patch("/api/v1/approvals/:id", async ({ request, params }) => {
    const ifMatch = request.headers.get("If-Match");
    log.patchCalls.push({ ifMatch });
    if (behaviour.patchStatus !== 200) {
      return HttpResponse.json(behaviour.patchBody ?? {}, { status: behaviour.patchStatus });
    }
    const body = (await request.json()) as { priority?: number };
    return HttpResponse.json({
      id: String(params.id),
      applicant: "赵明远",
      title: "季度采购预算追加 #001",
      status: "pending",
      priority: body.priority ?? 5,
      note: null,
      version: Number(ifMatch ?? "1") + 1,
      created_at: "2026-12-05T09:00:00+00:00",
      decided_at: null,
    });
  }),
];
