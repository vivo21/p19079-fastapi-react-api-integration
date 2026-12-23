import { keepPreviousData, useInfiniteQuery } from "@tanstack/react-query";
import { fetchApprovals } from "./approvals";
import type { ApprovalStatus } from "./types";

/** 列表分页 hook：界面不解析 cursor，只透传 next_cursor。 */
export function useApprovals(status: ApprovalStatus | null) {
  return useInfiniteQuery({
    queryKey: ["approvals", status],
    queryFn: ({ pageParam }) => fetchApprovals({ status, cursor: pageParam ?? null }),
    initialPageParam: null as string | null,
    getNextPageParam: (last) => last.next_cursor,
    placeholderData: keepPreviousData,
  });
}
