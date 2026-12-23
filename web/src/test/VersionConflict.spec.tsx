/** 版本冲突与字段错误的前端契约（3 例：2 必须拦下基线，1 是回归护栏）。 */
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";
import { App } from "../App";
import { getCallLog, resetBehaviour, resetCallLog, resetDecisionStore, setPatchConflict, setPatchUnprocessable } from "./handlers";

async function openPriorityEditor(user: ReturnType<typeof userEvent.setup>) {
  render(<App />);
  await waitFor(() => expect(screen.getByText(/季度采购预算追加 #001/)).toBeInTheDocument());
  await user.click(screen.getByRole("button", { name: /季度采购预算追加 #001/ }));
  await waitFor(() => expect(screen.getByLabelText("新优先级")).toBeInTheDocument());
}

describe("优先级更新与版本冲突", () => {
  beforeEach(() => {
    resetCallLog();
    resetBehaviour();
    resetDecisionStore();
  });

  it("保存优先级必须带 If-Match（手上那份的 version）", async () => {
    const user = userEvent.setup();
    await openPriorityEditor(user);

    const before = getCallLog().patchCalls.length;
    await user.clear(screen.getByLabelText("新优先级"));
    await user.type(screen.getByLabelText("新优先级"), "8");
    await user.click(screen.getByRole("button", { name: "保存优先级" }));
    await waitFor(() => expect(screen.getByText("优先级已保存")).toBeInTheDocument());

    const calls = getCallLog().patchCalls;
    expect(calls).toHaveLength(before + 1);
    expect(calls[before].ifMatch, "保存必须带 If-Match").toBe("1");
  });

  it("收到 409 时重新拉取列表并提示版本已更新", async () => {
    const user = userEvent.setup();
    await openPriorityEditor(user);
    setPatchConflict(4);

    const before = getCallLog().listGets;
    await user.click(screen.getByRole("button", { name: "保存优先级" }));

    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("版本已更新"));
    // 冲突后必须重新拉列表（契约写的是「恰好一次」：多拉说明又触发了别的刷新路径）
    await waitFor(() => expect(getCallLog().listGets).toBe(before + 1));
  });

  it("字段错误（422）展示服务端文案", async () => {
    const user = userEvent.setup();
    await openPriorityEditor(user);
    setPatchUnprocessable("priority 必须在 1 到 9 之间");

    await user.click(screen.getByRole("button", { name: "保存优先级" }));
    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("priority 必须在 1 到 9 之间"));
  });
});
