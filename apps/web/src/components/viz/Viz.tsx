/**
 * Algorithm visualiser for DSA lessons. A step shows one or more panels — an array with pointers, a
 * hash map, a stack, a tree, a graph, a linked list, a grid or a DP table. Panels are plain data;
 * cells keep their key between steps, so colours and pointers glide rather than jump.
 */
import type {
  ArrayViz, Cell, GraphViz, GridViz, LinesViz, ListViz, MapViz, SeqViz, TableViz, TreeViz, VizPanel, VizTone,
} from "@/api/client";
import { cn } from "@/lib/utils";

const TONE_BG: Record<VizTone, string> = {
  active: "var(--scene-yellow)", done: "var(--scene-slate)", found: "var(--scene-green)", bad: "var(--scene-rose)",
  dim: "transparent", blue: "var(--scene-blue)", amber: "var(--scene-orange)", violet: "var(--scene-violet)",
};
const TONE_STROKE: Record<VizTone, string> = {
  active: "var(--scene-ping)", done: "var(--scene-ink)", found: "var(--scene-res)", bad: "var(--scene-err)",
  dim: "var(--scene-grid)", blue: "var(--scene-req)", amber: "var(--scene-ping)", violet: "#8b5cf6",
};
const POINTER_COLORS = ["var(--scene-req)", "var(--scene-err)", "var(--scene-res)", "var(--scene-ping)", "#8b5cf6"];

export const fmt = (v: Cell | Cell[]): string =>
  Array.isArray(v) ? `[${v.map(fmt).join(", ")}]` : v === null ? "·" : typeof v === "boolean" ? (v ? "T" : "F") : String(v);

function cellStyle(tone?: VizTone) {
  return {
    background: tone ? TONE_BG[tone] : "var(--background)",
    borderColor: tone && tone !== "dim" ? TONE_STROKE[tone] : "var(--border)",
    opacity: tone === "dim" ? 0.35 : 1,
  };
}

function Title({ children }: { children?: string | null }) {
  return children ? <div className="mb-1.5 font-mono text-[10px] uppercase tracking-wider text-muted-foreground">{children}</div> : null;
}

// Cells are square until their text needs more room.
const CELL = "flex h-10 min-w-10 whitespace-pre px-1.5 items-center justify-center rounded-md border-2 font-mono text-sm transition-all duration-300";

function ArrayPanel({ p }: { p: ArrayViz }) {
  const byIndex: Record<number, string[]> = {};
  Object.entries(p.pointers).forEach(([name, i]) => { (byIndex[i] ??= []).push(name); });
  const names = Object.keys(p.pointers);
  return (
    <div>
      <Title>{p.title}</Title>
      <div className="flex flex-wrap gap-1">
        {p.values.map((v, i) => {
          const inWin = p.window && i >= p.window[0] && i <= p.window[1];
          return (
            <div key={i} className="flex flex-col items-center gap-1">
              <div className="h-4 font-mono text-[10px] text-muted-foreground">{p.notes[i] ?? ""}</div>
              <div className={cn(CELL, inWin && "ring-2 ring-offset-1 ring-[var(--scene-req)] ring-offset-transparent")}
                   style={cellStyle(p.tones[i])} data-testid="viz-cell">{fmt(v)}</div>
              {p.index && <div className="font-mono text-[10px] text-muted-foreground">{i}</div>}
              <div className="flex min-h-5 flex-col items-center">
                {(byIndex[i] ?? []).map((n) => (
                  <span key={n} className="font-mono text-[11px] font-semibold leading-tight transition-all"
                        style={{ color: POINTER_COLORS[names.indexOf(n) % POINTER_COLORS.length] }}>↑{n}</span>
                ))}
              </div>
            </div>
          );
        })}
        {p.values.length === 0 && <div className="font-mono text-xs text-muted-foreground">[ ] empty</div>}
      </div>
    </div>
  );
}

function GridPanel({ p }: { p: GridViz }) {
  const ptr: Record<string, string[]> = {};
  Object.entries(p.pointers).forEach(([n, [r, c]]) => { (ptr[`${r},${c}`] ??= []).push(n); });
  return (
    <div>
      <Title>{p.title}</Title>
      <div className="inline-grid gap-1" style={{ gridTemplateColumns: `repeat(${p.cells[0]?.length ?? 1}, minmax(2.5rem, max-content))` }}>
        {p.cells.flatMap((row, r) => row.map((v, c) => (
          <div key={`${r},${c}`} className={cn(CELL, "relative")} style={cellStyle(p.tones[`${r},${c}`])} data-testid="viz-cell">
            {fmt(v)}
            {ptr[`${r},${c}`] && <span className="absolute -bottom-1 -right-1 rounded bg-foreground px-1 font-mono text-[9px] text-background">{ptr[`${r},${c}`]!.join(",")}</span>}
          </div>
        )))}
      </div>
    </div>
  );
}

function SeqPanel({ p }: { p: SeqViz }) {
  const stack = p.type === "stack";
  return (
    <div>
      <Title>{p.title ?? p.type}</Title>
      <div className={cn("flex gap-1", stack ? "flex-col-reverse items-start" : "items-center")}>
        {p.items.map((v, i) => (
          <div key={i} className={cn(CELL, stack ? "h-8 min-w-16" : "")} style={cellStyle(p.tones[i])} data-testid="viz-cell">{fmt(v)}</div>
        ))}
        {p.items.length === 0 && <div className="font-mono text-xs text-muted-foreground">empty</div>}
      </div>
      <div className="mt-1 font-mono text-[10px] text-muted-foreground">{stack ? "↑ top" : "front ← … ← back"}</div>
    </div>
  );
}

function MapPanel({ p }: { p: MapViz }) {
  return (
    <div>
      <Title>{p.title ?? "hash map"}</Title>
      <div className="flex flex-col gap-1">
        {p.entries.map(([k, v], i) => (
          <div key={`${fmt(k)}-${i}`} className="flex items-center gap-1 transition-all" data-testid="viz-cell">
            <span className="min-w-10 rounded-md border-2 px-2 py-1 text-center font-mono text-sm" style={cellStyle(p.tones[fmt(k)])}>{fmt(k)}</span>
            <span className="text-muted-foreground">→</span>
            <span className="rounded-md border border-border px-2 py-1 font-mono text-sm">{fmt(v)}</span>
          </div>
        ))}
        {p.entries.length === 0 && <div className="font-mono text-xs text-muted-foreground">{"{ }"} empty</div>}
      </div>
    </div>
  );
}

function TablePanel({ p }: { p: TableViz }) {
  const deps = new Set(p.deps.map(([r, c]) => `${r},${c}`));
  const cur = p.current ? `${p.current[0]},${p.current[1]}` : null;
  return (
    <div className="overflow-x-auto">
      <Title>{p.title}</Title>
      <table className="border-separate border-spacing-1 font-mono text-sm">
        {p.cols.length > 0 && (
          <thead><tr>{p.rows.length > 0 && <th />}{p.cols.map((c, i) => <th key={i} className="px-1 text-[11px] font-normal text-muted-foreground">{c}</th>)}</tr></thead>
        )}
        <tbody>
          {p.cells.map((row, r) => (
            <tr key={r}>
              {p.rows.length > 0 && <th className="pr-1 text-right text-[11px] font-normal text-muted-foreground">{p.rows[r] ?? ""}</th>}
              {row.map((v, c) => {
                const k = `${r},${c}`;
                const tone: VizTone | undefined = k === cur ? "active" : deps.has(k) ? "blue" : p.tones[k];
                return <td key={c} className="h-9 min-w-9 rounded-md border-2 px-2 text-center transition-all duration-300" style={cellStyle(tone)} data-testid="viz-cell">{fmt(v)}</td>;
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// ---------------------------------------------------------------- SVG panels ----

const R = 18;

function Node({ x, y, label, tone, note }: { x: number; y: number; label: string; tone?: VizTone; note?: string }) {
  return (
    <g style={{ transition: "transform .3s" }} transform={`translate(${x},${y})`} data-testid="viz-node" opacity={tone === "dim" ? 0.35 : 1}>
      <circle r={R} fill={tone ? TONE_BG[tone] : "var(--background)"} stroke={tone && tone !== "dim" ? TONE_STROKE[tone] : "var(--scene-ink)"} strokeWidth={2} />
      <text textAnchor="middle" dominantBaseline="central" className="fill-foreground font-mono text-[13px]">{label}</text>
      {note && <text y={R + 13} textAnchor="middle" stroke="var(--background)" strokeWidth={4} paintOrder="stroke" className="fill-muted-foreground font-mono text-[10px] font-semibold">{note}</text>}
    </g>
  );
}

function Arrow({ id }: { id: string }) {
  return (
    <marker id={id} viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M0,0 L10,5 L0,10 z" fill="var(--scene-ink)" />
    </marker>
  );
}

/** Level-order array → node positions (complete-tree layout; missing children leave gaps). */
export function treeLayout(values: Cell[]) {
  type N = { i: number; v: Cell; depth: number; slot: number; parent: number | null };
  const nodes: N[] = [];
  if (!values.length || values[0] === null) return { nodes, depth: 0 };
  nodes.push({ i: 0, v: values[0]!, depth: 0, slot: 0, parent: null });
  const queue = [0];
  let k = 1;
  while (queue.length && k < values.length) {
    const pi = queue.shift()!;
    const parent = nodes.find((n) => n.i === pi)!;
    for (const side of [0, 1]) {
      if (k >= values.length) break;
      const v = values[k];
      if (v !== null && v !== undefined) {
        nodes.push({ i: k, v, depth: parent.depth + 1, slot: parent.slot * 2 + side, parent: pi });
        queue.push(k);
      }
      k++;
    }
  }
  return { nodes, depth: Math.max(...nodes.map((n) => n.depth)) };
}

function TreePanel({ p }: { p: TreeViz }) {
  const { nodes, depth } = treeLayout(p.values);
  const W = Math.max(240, 2 ** depth * 46), H = depth * 64 + 60;
  const pos = (n: { depth: number; slot: number }) => [((n.slot + 0.5) / 2 ** n.depth) * W, 28 + n.depth * 64] as const;
  const at = Object.fromEntries(nodes.map((n) => [n.i, n]));
  return (
    <div>
      <Title>{p.title}</Title>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} className="max-w-full">
        {nodes.filter((n) => n.parent !== null).map((n) => {
          const [x1, y1] = pos(at[n.parent!]!), [x2, y2] = pos(n);
          return <line key={`e${n.i}`} x1={x1} y1={y1} x2={x2} y2={y2} stroke="var(--scene-ink)" strokeOpacity={0.5} strokeWidth={1.5} />;
        })}
        {nodes.map((n) => { const [x, y] = pos(n); return <Node key={n.i} x={x} y={y} label={fmt(n.v)} tone={p.tones[n.i]} note={p.notes[n.i]} />; })}
        {nodes.length === 0 && <text x={10} y={20} className="fill-muted-foreground font-mono text-xs">empty tree</text>}
      </svg>
    </div>
  );
}

function GraphPanel({ p }: { p: GraphViz }) {
  const S = 70;
  const xs = Object.values(p.nodes).map((n) => n.x), ys = Object.values(p.nodes).map((n) => n.y);
  const minX = Math.min(...xs), minY = Math.min(...ys);
  const W = (Math.max(...xs) - minX) * S + 2 * (R + 24), H = (Math.max(...ys) - minY) * S + 2 * (R + 24);
  const P = (id: string) => [(p.nodes[id]!.x - minX) * S + R + 24, (p.nodes[id]!.y - minY) * S + R + 24] as const;
  const mid = `viz-arrow-${Object.keys(p.nodes).join("")}`.replace(/[^\w-]/g, "");
  return (
    <div>
      <Title>{p.title}</Title>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} className="max-w-full">
        <defs><Arrow id={mid} /></defs>
        {p.edges.map((e, i) => {
          const [x1, y1] = P(e.from), [x2, y2] = P(e.to);
          const d = Math.hypot(x2 - x1, y2 - y1) || 1, ux = (x2 - x1) / d, uy = (y2 - y1) / d;
          const a = [x1 + ux * R, y1 + uy * R], b = [x2 - ux * (R + (p.directed ? 3 : 0)), y2 - uy * (R + (p.directed ? 3 : 0))];
          return (
            <g key={i}>
              <line x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} strokeWidth={e.tone ? 3 : 1.5}
                    stroke={e.tone ? TONE_STROKE[e.tone] : "var(--scene-ink)"} strokeOpacity={e.tone ? 1 : 0.5}
                    markerEnd={p.directed ? `url(#${mid})` : undefined} />
              {e.w !== null && e.w !== undefined && (
                <text x={(x1 + x2) / 2 - uy * 10} y={(y1 + y2) / 2 + ux * 10} textAnchor="middle" dominantBaseline="central"
                      className="fill-muted-foreground font-mono text-[11px]">{String(e.w)}</text>
              )}
            </g>
          );
        })}
        {Object.entries(p.nodes).map(([id, n]) => { const [x, y] = P(id); return <Node key={id} x={x} y={y} label={n.label ?? id} tone={p.tones[id]} note={p.notes[id]} />; })}
      </svg>
    </div>
  );
}

function ListPanel({ p }: { p: ListViz }) {
  const W = 62, H = 76;
  const next = p.next ?? p.values.map((_, i) => (i + 1 < p.values.length ? i + 1 : null));
  const width = p.values.length * W + 60;
  const ptrAt: Record<string, string[]> = {};
  Object.entries(p.pointers).forEach(([n, i]) => { (ptrAt[i === null ? "null" : String(i)] ??= []).push(n); });
  const cx = (i: number) => 22 + i * W;
  const mid = `viz-list-${p.values.length}-${(p.title ?? "").replace(/\W/g, "")}`;
  return (
    <div>
      <Title>{p.title}</Title>
      <svg width={width} height={H} viewBox={`0 0 ${width} ${H}`} className="max-w-full">
        <defs><Arrow id={mid} /></defs>
        {next.map((j, i) => {
          if (j === null || j === undefined) return null;
          const fwd = j > i;
          if (Math.abs(j - i) === 1) {
            const x1 = cx(i) + (fwd ? R : -R), x2 = cx(j) + (fwd ? -R - 3 : R + 3);
            return <line key={i} x1={x1} y1={24} x2={x2} y2={24} stroke="var(--scene-ink)" strokeWidth={1.5} markerEnd={`url(#${mid})`} />;
          }
          const y = fwd ? 2 : 46;
          return <path key={i} d={`M${cx(i)},${fwd ? 6 : 42} C${cx(i)},${y} ${cx(j)},${y} ${cx(j)},${fwd ? 4 : 44}`} fill="none"
                       stroke="var(--scene-ink)" strokeWidth={1.5} markerEnd={`url(#${mid})`} />;
        })}
        {p.values.map((v, i) => <Node key={i} x={cx(i)} y={24} label={fmt(v)} tone={p.tones[i]} />)}
        {Object.entries(ptrAt).map(([k, ns]) => (
          <text key={k} x={k === "null" ? width - 24 : cx(Number(k))} y={64} textAnchor="middle"
                className="fill-[var(--scene-req)] font-mono text-[11px] font-semibold">{ns.join(",")}{k === "null" ? "→∅" : ""}</text>
        ))}
      </svg>
    </div>
  );
}

function LinesPanel({ p }: { p: LinesViz }) {
  const at: Record<number, string[]> = {};
  Object.entries(p.pointers).forEach(([name, i]) => { (at[i] ??= []).push(name); });
  return (
    <div className="max-w-full">
      <Title>{p.title}</Title>
      <div className="flex flex-col gap-1">
        {p.values.map((v, i) => (
          <div key={i} className="flex items-center gap-2">
            <div className="min-h-8 min-w-48 whitespace-pre-wrap rounded-md border-2 px-3 py-1 font-mono text-sm transition-all duration-300"
                 style={cellStyle(p.tones[i])} data-testid="viz-cell">{fmt(v)}</div>
            {at[i] && <span className="whitespace-nowrap font-mono text-[11px] font-semibold text-[var(--scene-req)]">← {at[i].join(", ")}</span>}
          </div>
        ))}
      </div>
    </div>
  );
}

export function VizPanelView({ p }: { p: VizPanel }) {
  switch (p.type) {
    case "array": return <ArrayPanel p={p} />;
    case "grid": return <GridPanel p={p} />;
    case "tree": return <TreePanel p={p} />;
    case "graph": return <GraphPanel p={p} />;
    case "list": return <ListPanel p={p} />;
    case "lines": return <LinesPanel p={p} />;
    case "stack": case "queue": return <SeqPanel p={p} />;
    case "map": return <MapPanel p={p} />;
    case "table": return <TablePanel p={p} />;
  }
}

export function Viz({ panels, className }: { panels: VizPanel[]; className?: string }) {
  return (
    <div className={cn("flex size-full flex-wrap content-center items-start justify-center-safe gap-x-10 gap-y-6 overflow-auto p-4", className)} role="img" aria-label="Algorithm state">
      {panels.map((p, i) => <VizPanelView key={i} p={p} />)}
    </div>
  );
}
