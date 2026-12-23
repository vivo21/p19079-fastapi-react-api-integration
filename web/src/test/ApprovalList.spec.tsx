/** 列表契约的前端侧（3 例，全部为回归护栏：基线与参考解都应通过）。 */
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { App } from "../App";
import { getCallLog } from "./handlers";

describe("审批列表", () => {
  it("渲染全部审批单并显示版本号", async () => {
    render(<App />);
    await waitFor(() => expect(screen.getByText(/季度采购预算追加 #001/)).toBeInTheDocument());
    // 服务端每页 3 条：首页应显示前两条，#003 在下一页（由加载更多用例覆盖）
    expect(screen.getByText(/差旅报销补充审批 #002/)).toBeInTheDocument();
    // 版本要显示出来，否则用户没法理解「版本已更新」
    expect(document.body.textContent).toContain("v1");
  });

  it("状态筛选切换后只留下对应状态的行", async () => {
    const user = userEvent.setup();
    render(<App />);
    await waitFor(() => expect(screen.getByText(/季度采购预算追加 #001/)).toBeInTheDocument());

    await user.click(screen.getByRole("button", { name: "待审" }));
    await waitFor(() => expect(screen.queryByText(/外包合同续签 #003/)).not.toBeInTheDocument());
    expect(screen.getByText(/季度采购预算追加 #001/)).toBeInTheDocument();
  });

  it("加载更多用服务端游标续上下一页，不重复已显示的行", async () => {
    const user = userEvent.setup();
    render(<App />);
    await waitFor(() => expect(screen.getByRole("button", { name: "加载更多" })).toBeInTheDocument());

    const before = getCallLog().listGets;
    await user.click(screen.getByRole("button", { name: "加载更多" }));
    await waitFor(() => expect(screen.getByText(/外包合同续签 #003/)).toBeInTheDocument());

    // 第二页必须是一次新请求，而不是把第一页重画一遍
    expect(getCallLog().listGets).toBe(before + 1);
    expect(screen.getAllByText(/季度采购预算追加 #001/)).toHaveLength(1);
  });
});
