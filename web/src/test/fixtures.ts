import type { Approval } from "../api/types";

/** 测试夹具：4 条待审、1 条已同意；MSW 固定每页 3 条，
 * 「加载更多」在界面上真实存在。 */
export function seedApprovals(): Approval[] {
  return [
    {
      id: "ap-0001",
      applicant: "赵明远",
      title: "季度采购预算追加 #001",
      status: "pending",
      priority: 5,
      note: null,
      version: 1,
      created_at: "2026-12-05T09:00:00+00:00",
      decided_at: null,
    },
    {
      id: "ap-0002",
      applicant: "林思彤",
      title: "差旅报销补充审批 #002",
      status: "pending",
      priority: 3,
      note: null,
      version: 1,
      created_at: "2026-12-04T09:00:00+00:00",
      decided_at: null,
    },
    {
      id: "ap-0004",
      applicant: "陈启航",
      title: "服务器扩容申请 #004",
      status: "pending",
      priority: 6,
      note: null,
      version: 1,
      created_at: "2026-12-02T09:00:00+00:00",
      decided_at: null,
    },
    {
      id: "ap-0005",
      applicant: "赵明远",
      title: "市场活动物料采购 #005",
      status: "pending",
      priority: 2,
      note: null,
      version: 1,
      created_at: "2026-12-01T09:00:00+00:00",
      decided_at: null,
    },
    {
      id: "ap-0003",
      applicant: "陈启航",
      title: "外包合同续签 #003",
      status: "approved",
      priority: 7,
      note: "已同意",
      version: 2,
      created_at: "2026-12-03T09:00:00+00:00",
      decided_at: "2026-12-03T12:00:00+00:00",
    },
  ];
}
