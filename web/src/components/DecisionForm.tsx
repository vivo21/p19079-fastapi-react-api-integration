import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { fetchApprovals, submitDecision, updateApproval } from "../api/approvals";
import { ApiError, type Approval } from "../api/types";

interface Props {
  approval: Approval;
  onRefreshList: () => void;
}

/** 决策与优先级编辑面板。
 *
 * 初始状态（第 2、3 轮反馈后仍未修）：
 * - 提交决策不带任何去重信息，连点两次就是两次请求；
 * - 改优先级不带版本信息，冲突只会弹一句通用报错，也不重新拉列表。
 */
export function DecisionForm({ approval, onRefreshList }: Props) {
  const [comment, setComment] = useState("");
  const [priority, setPriority] = useState(String(approval.priority));
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const decision = useMutation({
    mutationFn: () => submitDecision(approval.id, { decision: "approved", comment }),
    onSuccess: () => {
      setError(null);
      setNotice("决策已提交");
      onRefreshList();
    },
    onError: (err: unknown) => {
      setNotice(null);
      setError(err instanceof ApiError && err.serverMessage ? err.serverMessage : "提交失败，请重试");
    },
  });

  const patch = useMutation({
    mutationFn: () => updateApproval(approval.id, { priority: Number(priority) }),
    onSuccess: () => {
      setError(null);
      setNotice("优先级已保存");
    },
    onError: (err: unknown) => {
      setNotice(null);
      setError(err instanceof ApiError && err.serverMessage ? err.serverMessage : "保存失败，请重试");
    },
  });

  return (
    <section aria-label="decision-form">
      <h2>{approval.title}</h2>
      <p>
        申请人：{approval.applicant} · 当前优先级：{approval.priority}
      </p>
      <label>
        备注
        <textarea value={comment} onChange={(e) => setComment(e.target.value)} rows={3} />
      </label>
      <div>
        <button type="button" onClick={() => decision.mutate()}>
          同意
        </button>
      </div>
      <label>
        新优先级
        <input value={priority} onChange={(e) => setPriority(e.target.value)} aria-label="priority" />
      </label>
      <button type="button" onClick={() => patch.mutate()}>
        保存优先级
      </button>
      {error && <p role="alert">{error}</p>}
      {notice && <p aria-live="polite">{notice}</p>}
    </section>
  );
}
