import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { highlight } from "@/lib/highlight";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { GoDeeper } from "./Deeper";
import { amount, Order, Quiz, shuffled, Slides, Sort, Think } from "./Blocks";

// These two need a real browser.
vi.mock("@/components/code/CodeRunner", () => ({ CodeRunner: () => null }));
vi.mock("@/components/scene/Animation", () => ({ Animation: () => null }));
afterEach(cleanup);
const one = { q: "Which one?", options: ["A thing", "B thing", "C thing"], answer: 2, why: "Because of B." };

describe("article blocks", () => {
  it("explains a wrong and a right quiz answer", () => {
    render(<Quiz b={{ type: "quiz", title: null, questions: [one] } as never} />);
    expect(screen.queryByText("Because of B.")).toBeNull();
    fireEvent.click(screen.getByText("A thing"));
    const check = screen.queryByRole("button", { name: /check answer/i });
    if (check) fireEvent.click(check);
    expect(screen.getByText("Not quite")).toBeTruthy();
    expect(screen.getByText("Because of B.")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /try again/i }));
    fireEvent.click(screen.getByText("B thing"));
    const again = screen.queryByRole("button", { name: /check answer/i });
    if (again) fireEvent.click(again);
    expect(screen.getByText("Correct")).toBeTruthy();
  });

  it("never starts an ordering exercise solved", () => {
    for (let n = 3; n < 9; n++) {
      const s = shuffled(n);
      expect([...s].sort((a, b) => a - b)).toEqual(Array.from({ length: n }, (_, i) => i));
      expect(s.every((v, i) => v === i)).toBe(false);
    }
    render(<Order b={{ type: "order", prompt: "Order these", items: ["one", "two", "three"], why: "It counts up." } as never} />);
    fireEvent.click(screen.getByText("Check order"));
    expect(screen.queryByText("It counts up.")).toBeNull();
    fireEvent.click(screen.getByText("Show the order"));
    expect(screen.getByText("It counts up.")).toBeTruthy();
  });

  it("gives the reason only for the right bucket", () => {
    render(<Sort b={{ type: "sort", prompt: "Sort", buckets: ["X", "Y"], items: [{ text: "item", into: "Y", why: "It is a Y." }] } as never} />);
    fireEvent.click(screen.getByRole("button", { name: "X" }));
    expect(screen.queryByText("It is a Y.")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Y" }));
    expect(screen.getByText("It is a Y.")).toBeTruthy();
  });

  it("hides the model answer until asked", () => {
    render(<Think b={{ type: "think", prompt: "Why?", answer: "Therefore." } as never} />);
    expect(screen.queryByText("Therefore.")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: /show/i }));
    expect(screen.getByText("Therefore.")).toBeTruthy();
  });

  it("steps through a walkthrough drawn with data structures", () => {
    const frame = (title: string, at: number) => ({ title, text: `Now at ${at}.`, links: [], hot: [],
      viz: [{ type: "array", values: ["p", "q", "r"], pointers: { cursor: at }, tones: { [at]: "active" }, notes: {}, index: false }] });
    render(<Slides b={{ type: "slides", title: "Moving", frames: [frame("Start", 0), frame("Next word", 2)] } as never} />);
    for (const v of ["p", "q", "r", "↑cursor"]) expect(screen.getByText(v)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /^next/i }));
    expect(screen.getByText("Now at 2.")).toBeTruthy();
    expect(screen.getByRole("button", { name: /^next/i }).hasAttribute("disabled")).toBe(true);
  });

  it("writes amounts the way people do", () => {
    expect([amount(0.5, "$"), amount(15, "×"), amount(4200, "tokens")]).toEqual(["$0.50", "15×", "4,200 tokens"]);
  });
});

describe("highlight", () => {
  it("keeps every character and marks the parts", () => {
    const code = 'def f(x):  # note\n    return "a # b" + str(12)\n';
    const out = highlight(code, "python");
    expect(out.map((t) => t.text).join("")).toBe(code);
    expect(out.find((t) => t.kind === "comment")?.text).toBe("# note");
    expect(out.find((t) => t.kind === "string")?.text).toBe('"a # b"');
  });

  it("draws a part of Go deeper only once it is opened", () => {
    const step = { short: "One", chapter: "setup", title: "A coat check", body: ["Hand over a coat."], changes: [], metrics: {}, viz: [], scene: { entities: {}, links: {}, flows: [] } };
    const items = [{ id: "a/b/c", title: "Object store", metrics: [], steps: [step], explanation: "", code: [] }] as never;
    render(<QueryClientProvider client={new QueryClient()}><GoDeeper items={items} /></QueryClientProvider>);
    expect(screen.queryByText("Hand over a coat.")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: /A coat check/ }));
    expect(screen.getByText("Hand over a coat.")).toBeTruthy();
  });
});
