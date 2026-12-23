import { useState } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ApprovalList } from "./components/ApprovalList";
import { DecisionForm } from "./components/DecisionForm";
import type { Approval, ApprovalStatus } from "./api/types";

const STATUSES: { value: ApprovalStatus | null; label: string }[] = [
  { value: null, label: "全部" },
  { value: "pending", label: "待审" },
  { value: "approved", label: "已同意" },
  { value: "rejected", label: "已驳回" },
];

export function App() {
  const [client] = useState(() => new QueryClient());
  const [status, setStatus] = useState<ApprovalStatus | null>(null);
  const [selected, setSelected] = useState<Approval | null>(null);

  return (
    <QueryClientProvider client={client}>
      <main>
        <h1>审批台</h1>
        <nav aria-label="status-filter">
          {STATUSES.map((s) => (
            <button
              key={s.label}
              type="button"
              onClick={() => setStatus(s.value)}
              aria-pressed={status === s.value}
            >
              {s.label}
            </button>
          ))}
        </nav>
        <ApprovalList status={status} onPick={setSelected} selectedId={selected?.id ?? null} />
        {selected && (
          <DecisionForm approval={selected} onRefreshList={() => client.invalidateQueries({ queryKey: ["approvals"] })} />
        )}
      </main>
    </QueryClientProvider>
  );
}
