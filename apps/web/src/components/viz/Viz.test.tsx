import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";

import { render } from "@testing-library/react";
import { parse } from "yaml";
import { describe, expect, it } from "vitest";

import type { VizPanel } from "@/api/client";

import { treeLayout, Viz } from "./Viz";

/** The API always sends the optional collections; YAML files leave them out. */
const withDefaults = (p: Record<string, unknown>) =>
  ({ pointers: {}, tones: {}, notes: {}, deps: [], rows: [], cols: [], edges: [], index: true, ...p }) as unknown as VizPanel;

const draw = (p: Record<string, unknown>) => render(<Viz panels={[withDefaults(p)]} />).container;

describe("viz panels", () => {
  it("draws array cells with pointers and indices", () => {
    const c = draw({ type: "array", values: [5, 7, 9], pointers: { lo: 0, hi: 2 } });
    expect(c.querySelectorAll('[data-testid="viz-cell"]')).toHaveLength(3);
    expect(c.textContent).toContain("↑lo");
    expect(c.textContent).toContain("↑hi");
  });

  it.each([
    ["grid", { cells: [[1, 0], [0, 1]] }, 4],
    ["table", { cells: [[0, 1], [1, null]] }, 4],
    ["stack", { items: ["(", "["] }, 2],
    ["queue", { items: [1, 2, 3] }, 3],
    ["lines", { values: ["total = 0", "return total"], pointers: { cursor: 1 } }, 2],
    ["map", { entries: [["a", 1], ["b", [2, 3]]] }, 2],
  ])("draws a %s", (type, props, cells) => {
    expect(draw({ type, ...props }).querySelectorAll('[data-testid="viz-cell"]')).toHaveLength(cells);
  });

  it.each([
    ["tree", { values: [1, 2, 3, null, 4] }, 4],
    ["graph", { nodes: { a: { x: 0, y: 0 }, b: { x: 1, y: 0 } }, edges: [{ from: "a", to: "b", w: 3 }] }, 2],
    ["list", { values: [1, 2, 3], next: [1, 2, 0] }, 3],
  ])("draws a %s", (type, props, nodes) => {
    expect(draw({ type, ...props }).querySelectorAll('[data-testid="viz-node"]')).toHaveLength(nodes);
  });

  it("lays out a level-order tree with gaps", () => {
    const { nodes, depth } = treeLayout([1, null, 2, null, 3]);
    expect(nodes.map((n) => [n.v, n.depth, n.slot])).toEqual([[1, 0, 0], [2, 1, 1], [3, 2, 3]]);
    expect(depth).toBe(2);
  });
});

const DSA = path.resolve(__dirname, "../../../../../content/dsa");
const lessons = readdirSync(DSA, { recursive: true, encoding: "utf8" })
  .filter((f) => f.endsWith(".yaml"))
  .map((f) => [f, parse(readFileSync(path.join(DSA, f), "utf8")) as { steps: { viz: Record<string, unknown>[] }[] }] as const);

describe("DSA lesson visuals", () => {
  it("has lessons to check", () => {
    expect(lessons.length).toBeGreaterThanOrEqual(45);
  });

  it.each(lessons)("%s renders every step", (_file, doc) => {
    for (const [i, step] of doc.steps.entries()) {
      const { container, unmount } = render(<Viz panels={step.viz.map(withDefaults)} />);
      expect(container.textContent, `step ${i}`).not.toContain("undefined");
      expect(container.textContent, `step ${i}`).not.toContain("NaN");
      expect(container.querySelector('[role="img"]')!.childElementCount, `step ${i}`).toBe(step.viz.length);
      unmount();
    }
  });
});
