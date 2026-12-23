/** 决策提交的幂等契约（3 例：2 必须拦下基线，1 是回归护栏）。 */
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";
import { App } from "../App";
import { getCallLog, queueDecisionFailureOnce, resetBehaviour, resetCallLog, resetDecisionStore } from "./handlers";

async function openForm(user: ReturnType<typeof userEvent.setup>) {
  render(<App />);
  await waitFor(() => expect(screen.getByText(/季度采购预算追加 #001/)).toBeInTheDocument());
  await user.click(screen.getByRole("button", { name: /季度采购预算追加 #001/ }));
  await waitFor(() => expect(screen.getByRole("button", { name: "同意" })).toBeInTheDocument());
}

describe("决策提交", () => {
  beforeEach(() => {
    resetCallLog();
    resetBehaviour();
    resetDecisionStore();
  });

  it("连点两次同意只发一次请求", async () => {
    const user = userEvent.setup();
    await openForm(user);

    const btn = screen.getByRole("button", { name: "同意" });
    await user.click(btn);
    await user.click(btn);
    await waitFor(() => expect(screen.getByText("决策已提交")).toBeInTheDocument());

    // 处理中重复点击不该再发一次；真发两次就会像当初那样多出一个决策号
    expect(getCallLog().decisionPosts).toHaveLength(1);
  });

  it("提交带 Idempotency-Key，失败后重试必须复用同一把键", async () => {
    const user = userEvent.setup();
    queueDecisionFailureOnce();
    await openForm(user);

    await user.click(screen.getByRole("button", { name: "同意" }));
    await waitFor(() => expect(screen.getByRole("alert")).toBeInTheDocument());
    // 第一次失败后重试：键必须还是同一把，换键等于没做幂等
    await user.click(screen.getByRole("button", { name: "同意" }));
    await waitFor(() => expect(screen.getByText("决策已提交")).toBeInTheDocument());

    const posts = getCallLog().decisionPosts;
    expect(posts).toHaveLength(2);
    for (const p of posts) {
      expect(p.key, "提交必须带 Idempotency-Key").not.toBeNull();
      expect(p.key).toMatch(/^[A-Za-z0-9_-]{6,}$/);
    }
    expect(posts[1].key).toBe(posts[0].key);
  });

  it("决策成功后刷新列表", async () => {
    const user = userEvent.setup();
    await openForm(user);

    const before = getCallLog().listGets;
    await user.click(screen.getByRole("button", { name: "同意" }));
    await waitFor(() => expect(screen.getByText("决策已提交")).toBeInTheDocument());

    // 决策改变了状态，列表必须重新拉一次
    await waitFor(() => expect(getCallLog().listGets).toBeGreaterThan(before));
  });
});
