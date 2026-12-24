import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, expect, it, vi } from "vitest";

import { CourseOutline } from "./CourseOutline";

const lesson = (id: string, title: string) => ({ id, title, progress: null });
const tracks = [{
  id: "claude", title: "Claude",
  modules: [{ id: "claude/m", slug: "m", num: "01", title: "Module", lessons: [lesson("claude/m/a", "Lesson A"), lesson("claude/m/b", "Lesson B")] }],
}];
vi.mock("@/api/client", () => ({ useTracks: () => ({ data: tracks }) }));
afterEach(cleanup);

// Newer Chrome returns a promise from scrollIntoView. An effect that returns it crashes on the next lesson.
it("moves to the next lesson when scrollIntoView returns a promise", () => {
  Element.prototype.scrollIntoView = vi.fn(() => Promise.resolve()) as unknown as typeof Element.prototype.scrollIntoView;
  const at = (id: string) => <MemoryRouter><CourseOutline lessonId={id} /></MemoryRouter>;
  const { rerender } = render(at("claude/m/a"));
  rerender(at("claude/m/b"));
  expect(screen.getByText("Lesson B").closest("a")?.getAttribute("aria-current")).toBe("page");
});
