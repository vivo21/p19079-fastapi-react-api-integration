export type ApprovalStatus = "pending" | "approved" | "rejected";

export interface Approval {
  id: string;
  applicant: string;
  title: string;
  status: ApprovalStatus;
  priority: number;
  note: string | null;
  version: number;
  created_at: string;
  decided_at: string | null;
}

export interface ListResponse {
  items: Approval[];
  next_cursor: string | null;
  ordering?: string;
}

export interface DecisionResult {
  decision_id: string;
  approval_id: string;
  decision: "approved" | "rejected";
  version: number;
}

/** 带状态码与响应体的错误，界面据此区分「字段错误」和「别的错」。 */
export class ApiError extends Error {
  status: number;
  body: unknown;

  constructor(status: number, body: unknown) {
    super(`api_error_${status}`);
    this.status = status;
    this.body = body;
  }

  /** 后端给的可读文案（字段校验错误会带 message）。 */
  get serverMessage(): string | null {
    if (this.body && typeof this.body === "object" && "message" in this.body) {
      const m = (this.body as { message?: unknown }).message;
      if (typeof m === "string" && m.length > 0) return m;
    }
    return null;
  }
}
