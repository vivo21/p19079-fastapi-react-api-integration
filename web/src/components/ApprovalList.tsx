import { useApprovals } from "../api/useApprovals";
import type { Approval, ApprovalStatus } from "../api/types";

interface Props {
  status: ApprovalStatus | null;
  onPick: (a: Approval) => void;
  selectedId: string | null;
}

/** 列表 + 加载更多。初始状态按 cursor 翻页，界面不解析 cursor。 */
export function ApprovalList({ status, onPick, selectedId }: Props) {
  const query = useApprovals(status);

  if (query.isPending) return <p>加载中…</p>;
  if (query.isError) return <p role="alert">列表加载失败</p>;

  const items = query.data.pages.flatMap((page) => page.items);
  return (
    <section aria-label="approval-list">
      <ul>
        {items.map((a) => (
          <li key={a.id}>
            <button
              type="button"
              className={a.id === selectedId ? "picked" : undefined}
              onClick={() => onPick(a)}
            >
              {a.title}（{a.status}·v{a.version}）
            </button>
          </li>
        ))}
      </ul>
      {query.hasNextPage && (
        <button type="button" onClick={() => query.fetchNextPage()}>
          加载更多
        </button>
      )}
    </section>
  );
}
