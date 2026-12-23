/** 接口层：三个端点的 fetch 封装。
 *
 * 初始状态：只按第一轮联调时的理解写——列表用 cursor 翻页，
 * 决策 POST 不带任何去重头，PATCH 不带版本头。
 */
import { ApiError, type ApprovalStatus, type ListResponse } from "./types";

const BASE = "/api/v1";

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const resp = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init.headers ?? {}) },
  });
  const body = await resp.json().catch(() => null);
  if (!resp.ok) throw new ApiError(resp.status, body);
  return body as T;
}

export function fetchApprovals(params: {
  status?: ApprovalStatus | null;
  cursor?: string | null;
  limit?: number;
}): Promise<ListResponse> {
  const q = new URLSearchParams();
  if (params.status) q.set("status", params.status);
  if (params.cursor) q.set("cursor", params.cursor);
  q.set("limit", String(params.limit ?? 20));
  return request<ListResponse>(`/approvals?${q.toString()}`);
}

export function submitDecision(
  approvalId: string,
  payload: { decision: "approved" | "rejected"; comment?: string },
): Promise<unknown> {
  return request(`/approvals/${approvalId}/decision`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateApproval(
  approvalId: string,
  payload: { priority?: number; note?: string },
): Promise<unknown> {
  return request(`/approvals/${approvalId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}
