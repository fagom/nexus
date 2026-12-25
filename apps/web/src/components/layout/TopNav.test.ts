import { expect, it, vi } from "vitest";
import { MINE, NAV } from "./TopNav";

vi.mock("@/lib/theme", () => ({ useTheme: () => ["light", () => {}] }));

it("links to every page a learner keeps work on", () => {
  const links = [...NAV.map(([, to]) => to), ...MINE.map(([, to]) => to)];
  for (const to of ["/courses", "/problems", "/playground", "/submissions", "/snippets", "/notes", "/bookmarks", "/interviews"]) expect(links).toContain(to);
});
