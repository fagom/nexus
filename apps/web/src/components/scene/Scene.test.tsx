import { readdirSync, readFileSync, statSync } from "node:fs";
import path from "node:path";

import { render } from "@testing-library/react";
import { parse } from "yaml";
import { describe, expect, it } from "vitest";

import type { Scene } from "@/api/client";

import { flowPoints, frameOf, labelAt, linkPoints, SceneView, U } from "./Scene";

const ent = (x: number, y: number, extra: object = {}) => ({ kind: "server", x, y, tags: [], state: "normal", lines: [], ...extra });

const twoBoxes: Scene = {
  entities: { a: ent(0, 0, { label: "client", kind: "client" }), b: ent(4, 0, { label: "server" }) },
  links: { ab: { from: "a", to: "b", label: "GET /", style: "solid", via: [], both: false } },
  flows: [{ route: ["ab"], kind: "req", bounce: false, rate: 1, count: 1 }],
} as unknown as Scene;

describe("scene geometry", () => {
  it("clips links to the card edges instead of the centres", () => {
    const pts = linkPoints(twoBoxes.links.ab!, twoBoxes.entities);
    const start = pts[0]!, end = pts[pts.length - 1]!;
    expect(start[0]).toBeGreaterThan(0);
    expect(end[0]).toBeLessThan(4 * U);
    expect(start[1]).toBeCloseTo(end[1]);
  });

  it("chains a flow along every link in its route", () => {
    const scene = {
      ...twoBoxes,
      entities: { ...twoBoxes.entities, c: ent(8, 0, { label: "db", kind: "db" }) },
      links: { ...twoBoxes.links, bc: { from: "b", to: "c", style: "solid", via: [], both: false } },
      flows: [{ route: ["ab", "bc"], kind: "req", bounce: false, rate: 1, count: 1 }],
    } as unknown as Scene;
    const pts = flowPoints(scene.flows[0]!, scene);
    expect(pts[0]![0]).toBeLessThan(U);
    expect(pts[pts.length - 1]![0]).toBeGreaterThan(7 * U);
  });
});

describe("opposite links", () => {
  it("gives each direction a lane of its own", () => {
    const ab = twoBoxes.links.ab!, ba = { ...ab, from: "b", to: "a" };
    const links = { ab, ba };
    const [, y1] = labelAt(ab, twoBoxes.entities, links), [, y2] = labelAt(ba, twoBoxes.entities, links);
    expect(Math.abs(y1 - y2)).toBeGreaterThan(19);
    expect(labelAt(ab, twoBoxes.entities)[1]).toBe(0);
  });
});

describe("SceneView", () => {
  it("renders entities, labels and the link label", () => {
    const { container } = render(<SceneView scene={twoBoxes} label="demo" />);
    expect(container.querySelector("svg")?.getAttribute("aria-label")).toBe("demo");
    const text = container.textContent ?? "";
    expect(text).toContain("client");
    expect(text).toContain("server");
    expect(text).toContain("GET /");
  });

  it("keeps the same view across steps when given a frame", () => {
    const first = { entities: { a: twoBoxes.entities.a }, links: {}, flows: [] } as unknown as Scene;
    const frame = frameOf([first, twoBoxes]);
    const { container, rerender } = render(<SceneView scene={first} frame={frame} />);
    const before = container.querySelector("svg")!.getAttribute("viewBox");
    rerender(<SceneView scene={twoBoxes} frame={frame} />);
    expect(container.querySelector("svg")!.getAttribute("viewBox")).toBe(before);
  });

  it("adds and removes entities between steps", () => {
    const { container, rerender } = render(<SceneView scene={twoBoxes} />);
    const next = {
      entities: { a: twoBoxes.entities.a, cache: ent(4, 3, { kind: "cache", label: "redis" }) },
      links: {}, flows: [],
    } as unknown as Scene;
    rerender(<SceneView scene={next} />);
    const text = container.textContent ?? "";
    expect(text).toContain("redis");
    expect(text).not.toContain("server");
  });
});

// Every step of every real lesson must render. This catches unknown entity kinds, links to missing
// entities and other content mistakes before a learner sees a blank diagram.
const CONTENT = path.resolve(__dirname, "../../../../../content");

function lessonFiles(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const p = path.join(dir, name);
    if (statSync(p).isDirectory()) return lessonFiles(p);
    return name.endsWith(".yaml") && !name.startsWith("_") ? [p] : [];
  });
}

const lessons = ["system-design", "machine-learning", "ai-system-design/_in-depth"]
  .flatMap((t) => lessonFiles(path.join(CONTENT, t)))
  .map((f) => ({ file: path.relative(CONTENT, f), doc: parse(readFileSync(f, "utf8")) as { steps?: { scene?: Scene }[] } }))
  .filter((l) => l.doc?.steps?.length);

describe("content scenes", () => {
  it("has step-through lessons to check", () => {
    expect(lessons.length).toBeGreaterThan(20);
  });

  it.each(lessons.map((l) => [l.file, l] as const))("%s renders every step", (_file, l) => {
    for (const [i, step] of l.doc.steps!.entries()) {
      const scene = {
        entities: Object.fromEntries(Object.entries(step.scene?.entities ?? {}).map(([id, e]) =>
          [id, { tags: [], state: "normal", lines: [], ...(e as object) }])),
        links: Object.fromEntries(Object.entries(step.scene?.links ?? {}).map(([id, k]) =>
          [id, { style: "solid", via: [], both: false, ...(k as object) }])),
        flows: (step.scene?.flows ?? []).map((f) => ({ kind: "req", bounce: false, rate: 1, count: 1, ...(f as object) })),
      } as unknown as Scene;
      const { container, unmount } = render(<SceneView scene={scene} />);
      expect(container.querySelector("svg"), `step ${i}`).not.toBeNull();
      unmount();
    }
  });
});
