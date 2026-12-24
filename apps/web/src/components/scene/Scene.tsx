/**
 * The lesson diagram engine. A scene is plain data — entities on a grid, links between them, and
 * flows (animated packets) along routes of links. Steps swap scenes; entities with the same id glide
 * to their new position, new ones pop in, and removed ones disappear, so the diagram "evolves".
 */
import {
  Archive, ArrowUpDown, Binary, Bot, Boxes, BrainCircuit, Clock, Cpu, Database, DoorOpen, Earth, FileSpreadsheet, FileText,
  Globe, Box as BoxIcon, Lock, Monitor, Search, Server, ShieldCheck, Sparkles, Split, StickyNote, Table2, User, Users, Waves,
  Wrench, Zap, Cog, ListOrdered, MapPinned, type LucideIcon,
} from "lucide-react";
import { useMemo, useRef } from "react";

import type { Entity, Flow, Link, Scene as SceneT, Tag } from "@/api/client";

export const U = 78; // px per grid unit
const CARD_W = 66;
const LANE = 11;  // how far each of two opposite links moves aside
const CARD_H = 58;
const SPEED = 170; // px per second for flows

type Kind = { icon: LucideIcon; color: string; shape?: "card" | "db" | "queue" };
const KINDS: Record<string, Kind> = {
  client: { icon: Monitor, color: "blue" }, crowd: { icon: Users, color: "blue" }, user: { icon: User, color: "blue" },
  dns: { icon: Globe, color: "yellow" }, lb: { icon: Split, color: "orange" }, server: { icon: Server, color: "blue" },
  db: { icon: Database, color: "violet", shape: "db" }, cache: { icon: Zap, color: "rose" }, cdn: { icon: Earth, color: "teal" },
  queue: { icon: ListOrdered, color: "orange", shape: "queue" }, stream: { icon: Waves, color: "orange", shape: "queue" },
  blob: { icon: Archive, color: "slate" }, service: { icon: BoxIcon, color: "green" }, gateway: { icon: DoorOpen, color: "orange" },
  worker: { icon: Cog, color: "green" }, search: { icon: Search, color: "teal" }, lock: { icon: Lock, color: "slate" },
  clock: { icon: Clock, color: "yellow" }, region: { icon: MapPinned, color: "slate" },
  llm: { icon: Sparkles, color: "violet" }, gpu: { icon: Cpu, color: "green" }, embedder: { icon: Binary, color: "teal" },
  vectordb: { icon: Boxes, color: "violet", shape: "db" }, reranker: { icon: ArrowUpDown, color: "orange" }, agent: { icon: Bot, color: "blue" },
  tool: { icon: Wrench, color: "yellow" }, guardrail: { icon: ShieldCheck, color: "green" }, featurestore: { icon: Table2, color: "teal", shape: "db" },
  model: { icon: BrainCircuit, color: "violet" }, dataset: { icon: FileSpreadsheet, color: "slate" }, doc: { icon: FileText, color: "slate" },
  note: { icon: StickyNote, color: "yellow" },
};

const TONE: Record<Tag["tone"], string> = {
  red: "var(--scene-err)", green: "var(--scene-res)", amber: "var(--scene-ping)", blue: "var(--scene-req)", violet: "#8b5cf6", slate: "#64748b",
};
const FLOW_COLOR: Record<Flow["kind"], string> = {
  req: "var(--scene-req)", res: "var(--scene-res)", ping: "var(--scene-ping)", err: "var(--scene-err)", data: "#8b5cf6",
};

const fill = (c: string) => `var(--scene-${c === "sand" ? "orange" : c})`;
const isBox = (e: Entity) => e.kind === "zone" || e.kind === "panel";

function center(e: Entity): [number, number] {
  if (isBox(e)) return [(e.x + (e.w ?? 3) / 2) * U, (e.y + (e.h ?? 2) / 2) * U];
  return [e.x * U, e.y * U];
}

function bounds(scene: SceneT, compact = false) {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const e of Object.values(scene.entities)) {
    if (isBox(e)) {
      x0 = Math.min(x0, e.x * U); y0 = Math.min(y0, e.y * U);
      x1 = Math.max(x1, (e.x + (e.w ?? 3)) * U); y1 = Math.max(y1, (e.y + (e.h ?? 2)) * U);
    } else {
      const tags = e.tags.length * 20;
      x0 = Math.min(x0, e.x * U - 70); x1 = Math.max(x1, e.x * U + 70);
      y0 = Math.min(y0, e.y * U - CARD_H / 2 - 8 - tags); y1 = Math.max(y1, e.y * U + CARD_H / 2 + 40);
    }
  }
  for (const l of Object.values(scene.links)) for (const [x, y] of l.via) {
    x0 = Math.min(x0, x * U); x1 = Math.max(x1, x * U); y0 = Math.min(y0, y * U); y1 = Math.max(y1, y * U);
  }
  if (!isFinite(x0)) return { x: -200, y: -150, w: 400, h: 300 };
  // Never zoom in past the size of a typical 4–5 node scene, so a single box doesn't fill the canvas.
  const pad = 24, minW = 620, minH = compact ? 150 : 340;
  const w = Math.max(minW, x1 - x0 + 2 * pad), h = Math.max(minH, y1 - y0 + 2 * pad);
  const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
  return { x: cx - w / 2, y: cy - h / 2, w, h };
}

/** Clip a segment end so it stops at the edge of an entity's card instead of its centre. */
function clip(from: [number, number], to: [number, number], e: Entity | undefined): [number, number] {
  if (!e) return to;
  const [dx, dy] = [to[0] - from[0], to[1] - from[1]];
  const len = Math.hypot(dx, dy) || 1;
  let hw = CARD_W / 2 + 6, hh = CARD_H / 2 + 6;
  if (isBox(e)) { hw = ((e.w ?? 3) * U) / 2 + 4; hh = ((e.h ?? 2) * U) / 2 + 4; }
  const t = Math.min(Math.abs(hw / (dx || 1e-9)), Math.abs(hh / (dy || 1e-9)));
  const back = Math.min(len * 0.45, t * len) ;
  return [to[0] - (dx / len) * back, to[1] - (dy / len) * back];
}

/** Two straight links that run in opposite directions between the same entities, so they need a lane each. */
const paired = (l: Link, links: Record<string, Link>) =>
  !l.via.length && Object.values(links).some((o) => o.from === l.to && o.to === l.from && !o.via.length);

export function linkPoints(l: Link, ents: Record<string, Entity>, links: Record<string, Link> = {}): [number, number][] {
  const a = ents[l.from]!, b = ents[l.to]!;
  const pts: [number, number][] = [center(a), ...l.via.map(([x, y]) => [x * U, y * U] as [number, number]), center(b)];
  pts[0] = clip(pts[1]!, pts[0]!, a);
  pts[pts.length - 1] = clip(pts[pts.length - 2]!, pts[pts.length - 1]!, b);
  if (paired(l, links)) {
    const [p, q] = [pts[0]!, pts[1]!], len = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1;
    const n = [((q[1] - p[1]) / len) * LANE, (-(q[0] - p[0]) / len) * LANE];
    return pts.map(([x, y]) => [x + n[0]!, y + n[1]!]);
  }
  return pts;
}

/** Where a link's label sits. Steep pairs move theirs apart along the line, because a lane is narrower than a label. */
export function labelAt(l: Link, ents: Record<string, Entity>, links: Record<string, Link> = {}): [number, number] {
  const pts = linkPoints(l, ents, links);
  if (pts.length > 2) return pts[Math.floor(pts.length / 2)]!;
  const [p, q] = [pts[0]!, pts[1]!];
  const t = paired(l, links) && Math.abs(q[1] - p[1]) > Math.abs(q[0] - p[0]) * 0.3 ? 0.3 : 0.5;
  return [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t];
}
export const labelWidth = (label: string) => Math.max(40, label.length * 6.2 + 14);

const toPath = (pts: [number, number][]) => pts.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)}`).join(" ");

function pathLength(pts: [number, number][]) {
  let s = 0;
  for (let i = 1; i < pts.length; i++) s += Math.hypot(pts[i]![0] - pts[i - 1]![0], pts[i]![1] - pts[i - 1]![1]);
  return s;
}

/** Points of a flow: the route's links joined end to end (each link reversed if needed to continue the path). */
export function flowPoints(f: Flow, scene: SceneT): [number, number][] {
  const out: [number, number][] = [];
  let at: string | null = null;
  for (const id of f.route) {
    const l = scene.links[id];
    if (!l) continue;
    let pts = linkPoints(l, scene.entities, scene.links);
    let end = l.to;
    if (at !== null && l.to === at) { pts = [...pts].reverse(); end = l.from; }
    else if (at === null && f.route.length > 1) {
      const nxt = scene.links[f.route[1]!];
      if (nxt && (l.from === nxt.from || l.from === nxt.to)) { pts = [...pts].reverse(); end = l.from; }
    }
    out.push(...(out.length ? pts.slice(0) : pts));
    at = end;
  }
  return out;
}

function Tags({ tags, y }: { tags: Tag[]; y: number }) {
  return (
    <>
      {tags.map((t, i) => {
        const w = Math.max(40, t.text.length * 6.4 + 16);
        return (
          <g key={i} transform={`translate(0 ${y - i * 20})`}><g className="scene-in">
            <rect x={-w / 2} y={-16} width={w} height={17} rx={8.5} fill="var(--scene-bg)" stroke={TONE[t.tone]} strokeWidth={1.3} />
            <text x={0} y={-4} textAnchor="middle" fontSize={10.5} fontWeight={600} fill={TONE[t.tone]} fontFamily="var(--font-mono)">{t.text}</text>
          </g></g>
        );
      })}
    </>
  );
}

function Node({ id, e, fresh }: { id: string; e: Entity; fresh: boolean }) {
  const k = KINDS[e.kind] ?? KINDS.service!;
  const Icon = k.icon;
  const color = fill(e.color ?? k.color);
  const dead = e.state === "dead";
  const [cx, cy] = center(e);
  const tags = dead && !e.tags.some((t) => t.text === "DOWN") ? [{ text: "DOWN", tone: "red" as const }, ...e.tags] : e.tags;
  const w = CARD_W, h = CARD_H;
  return (
    <g data-id={id} style={{ transform: `translate(${cx}px, ${cy}px)`, transition: "transform .55s cubic-bezier(.4,.1,.2,1), opacity .4s" }}
       opacity={e.state === "faded" ? 0.35 : dead ? 0.55 : 1}>
      <g className={fresh ? "scene-in" : undefined}>
        {e.state === "hot" && <rect x={-w / 2 - 6} y={-h / 2 - 6} width={w + 12} height={h + 12} rx={16} fill="none" stroke="var(--scene-err)" strokeWidth={2} className="scene-pulse" />}
        {e.state === "new" && <rect x={-w / 2 - 5} y={-h / 2 - 5} width={w + 10} height={h + 10} rx={15} fill="none" stroke="var(--nexus-accent)" strokeWidth={2} strokeDasharray="4 4" />}
        {k.shape === "db" ? (
          <g>
            <path d={`M${-w / 2},${-h / 2 + 8} v${h - 16} a${w / 2},8 0 0 0 ${w},0 v${-(h - 16)}`} fill={color} stroke="var(--scene-ink)" strokeWidth={1.8} />
            <ellipse cx={0} cy={-h / 2 + 8} rx={w / 2} ry={8} fill={color} stroke="var(--scene-ink)" strokeWidth={1.8} />
          </g>
        ) : (
          <>
            <rect x={-w / 2 + 3} y={-h / 2 + 4} width={w} height={h} rx={12} fill="var(--scene-ink)" opacity={0.18} />
            <rect x={-w / 2} y={-h / 2} width={w} height={h} rx={12} fill={color} stroke="var(--scene-ink)" strokeWidth={1.8} />
          </>
        )}
        <Icon x={-11} y={k.shape === "db" ? -6 : -14} width={22} height={22} stroke="var(--scene-ink)" strokeWidth={1.8} />
        {k.shape === "queue" && (
          <g transform={`translate(${-w / 2 + 9} ${h / 2 - 15})`}>
            {Array.from({ length: 6 }).map((_, i) => (
              <rect key={i} x={i * 8.2} y={0} width={6.5} height={8} rx={1.5} stroke="var(--scene-ink)" strokeWidth={1}
                    fill={i < Math.min(6, e.count ?? 3) ? "var(--scene-ink)" : "transparent"} opacity={0.7} />
            ))}
          </g>
        )}
        {e.count != null && k.shape !== "queue" && (
          <g transform={`translate(${w / 2 - 4} ${-h / 2 + 4})`}>
            <circle r={11} fill="var(--scene-ink)" />
            <text y={3.8} textAnchor="middle" fontSize={10.5} fontWeight={700} fill="var(--scene-bg)" fontFamily="var(--font-mono)">
              {e.count > 999 ? `${Math.round(e.count / 1000)}k` : e.count}
            </text>
          </g>
        )}
        {dead && <path d={`M${-w / 2 + 8},${-h / 2 + 8} L${w / 2 - 8},${h / 2 - 8} M${w / 2 - 8},${-h / 2 + 8} L${-w / 2 + 8},${h / 2 - 8}`} stroke="var(--scene-err)" strokeWidth={3} strokeLinecap="round" />}
        {e.load != null && !dead && (
          <g transform={`translate(${-w / 2} ${h / 2 + 5})`}>
            <rect width={w} height={5} rx={2.5} fill="var(--scene-grid)" />
            <rect width={w * e.load} height={5} rx={2.5} style={{ transition: "width .5s" }}
                  fill={e.load > 0.85 ? "var(--scene-err)" : e.load > 0.6 ? "var(--scene-ping)" : "var(--scene-res)"} />
          </g>
        )}
        {e.label && <text y={h / 2 + (e.load != null ? 24 : 18)} textAnchor="middle" fontSize={12.5} fontWeight={600} fill="var(--scene-ink)">{e.label}</text>}
        {e.sub && <text y={h / 2 + (e.load != null ? 38 : 32)} textAnchor="middle" fontSize={10.5} fill="var(--scene-ink)" opacity={0.65} fontFamily="var(--font-mono)">{e.sub}</text>}
        <Tags tags={tags} y={-h / 2 - 6} />
      </g>
    </g>
  );
}

function BoxEntity({ e, fresh }: { e: Entity; fresh: boolean }) {
  const w = (e.w ?? 3) * U, h = (e.h ?? 2) * U;
  if (e.kind === "zone") {
    return (
      <g style={{ transform: `translate(${e.x * U}px, ${e.y * U}px)`, transition: "transform .55s" }}><g className={fresh ? "scene-in" : undefined}>
        <rect width={w} height={h} rx={18} fill={e.color ? fill(e.color) : "var(--scene-grid)"} fillOpacity={0.35} stroke="var(--scene-ink)" strokeOpacity={0.35} strokeDasharray="6 5" strokeWidth={1.5} />
        {e.label && <text x={14} y={20} fontSize={11} fontWeight={700} fill="var(--scene-ink)" opacity={0.7} fontFamily="var(--font-mono)" style={{ textTransform: "uppercase", letterSpacing: ".08em" }}>{e.label}</text>}
        {e.sub && <text x={14} y={35} fontSize={10.5} fill="var(--scene-ink)" opacity={0.55}>{e.sub}</text>}
      </g></g>
    );
  }
  return (
    <g style={{ transform: `translate(${e.x * U}px, ${e.y * U}px)`, transition: "transform .55s" }}><g className={fresh ? "scene-in" : undefined}>
      <rect x={3} y={4} width={w} height={h} rx={12} fill="var(--scene-ink)" opacity={0.15} />
      <rect width={w} height={h} rx={12} fill="var(--scene-bg)" stroke="var(--scene-ink)" strokeWidth={1.6} />
      {e.label && <text x={14} y={24} fontSize={12.5} fontWeight={700} fill="var(--scene-ink)">{e.label}</text>}
      {e.lines.map((ln, i) => (
        <text key={i} x={14} y={46 + i * 18} fontSize={11.5} fill="var(--scene-ink)" opacity={ln.startsWith("—") || ln.startsWith("#") ? 0.6 : 0.9} fontFamily="var(--font-mono)" xmlSpace="preserve">
          {ln.replace(/^#\s?/, "")}
        </text>
      ))}
    </g></g>
  );
}

function LinkView({ id, l, scene }: { id: string; l: Link; scene: SceneT }) {
  const d = toPath(linkPoints(l, scene.entities, scene.links));
  const mid = labelAt(l, scene.entities, scene.links);
  const op = l.style === "faint" ? 0.22 : 0.85;
  const lw = l.label ? labelWidth(l.label) : 0;
  return (
    <g opacity={op} style={{ transition: "opacity .4s" }}>
      <path d={d} fill="none" stroke="var(--scene-ink)" strokeWidth={1.7} strokeDasharray={l.style === "dashed" ? "6 5" : undefined}
            markerEnd={`url(#nx-arrow)`} markerStart={l.both ? `url(#nx-arrow-start)` : undefined} data-link={id} />
      {l.label && l.style !== "faint" && (
        <g transform={`translate(${mid[0]} ${mid[1]})`}>
          <rect x={-lw / 2} y={-10} width={lw} height={19} rx={9.5} fill="var(--scene-bg)" stroke="var(--scene-ink)" strokeOpacity={0.25} />
          <text y={3.5} textAnchor="middle" fontSize={10.5} fill="var(--scene-ink)" fontFamily="var(--font-mono)">{l.label}</text>
        </g>
      )}
    </g>
  );
}

function FlowView({ f, scene, i }: { f: Flow; scene: SceneT; i: number }) {
  const pts = flowPoints(f, scene);
  if (pts.length < 2) return null;
  const d = toPath(pts);
  const len = pathLength(pts);
  const dur = Math.max(0.6, len / (SPEED * f.rate)) * (f.bounce ? 2 : 1);
  const color = FLOW_COLOR[f.kind];
  const back = f.kind === "req" ? FLOW_COLOR.res : color;
  return (
    <g>
      {Array.from({ length: Math.max(1, f.count) }).map((_, k) => {
        const begin = `${((k * dur) / Math.max(1, f.count) + i * 0.15).toFixed(2)}s`;
        return (
          <circle key={k} r={5.5} fill={color} stroke="var(--scene-bg)" strokeWidth={1.5}>
            <animateMotion dur={`${dur.toFixed(2)}s`} repeatCount="indefinite" path={d} begin={begin} calcMode="linear"
                           {...(f.bounce ? { keyPoints: "0;1;0", keyTimes: "0;0.5;1" } : {})} />
            {f.bounce && <animate attributeName="fill" dur={`${dur.toFixed(2)}s`} repeatCount="indefinite" begin={begin} calcMode="discrete" values={`${color};${back}`} keyTimes="0;0.5" />}
          </circle>
        );
      })}
    </g>
  );
}

/** Every entity and link of a lesson's steps at once, so the view can be framed for all of them. */
export function frameOf(scenes: SceneT[]): SceneT {
  const all = <T,>(pick: (s: SceneT) => Record<string, T>) =>
    Object.fromEntries(scenes.flatMap((s, i) => Object.entries(pick(s)).map(([k, v]) => [`${i}:${k}`, v])));
  return { entities: all((s) => s.entities), links: all((s) => s.links), flows: [] };
}

export function SceneView({ scene, frame, className, label, compact }: { scene: SceneT; frame?: SceneT; className?: string; label?: string; compact?: boolean }) {
  const seen = useRef<Set<string>>(new Set());
  // With a frame, parts appear in place instead of the whole picture rescaling on every step.
  const b = useMemo(() => bounds(frame ?? scene, compact), [frame, scene, compact]);
  // Entities not on screen before this render animate in.
  const fresh = new Set(Object.keys(scene.entities).filter((id) => !seen.current.has(id)));
  queueMicrotask(() => { seen.current = new Set(Object.keys(scene.entities)); });
  const boxes = Object.entries(scene.entities).filter(([, e]) => e.kind === "zone");
  const panels = Object.entries(scene.entities).filter(([, e]) => e.kind === "panel");
  const nodes = Object.entries(scene.entities).filter(([, e]) => !isBox(e));
  const flowKey = JSON.stringify(scene.flows) + JSON.stringify(scene.links);
  return (
    <svg viewBox={`${b.x} ${b.y} ${b.w} ${b.h}`} className={className} role="img" aria-label={label ?? "Diagram"}
         style={{ transition: "all .5s" }} preserveAspectRatio="xMidYMid meet">
      <defs>
        <marker id="nx-arrow" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M0,0 L10,5 L0,10 z" fill="var(--scene-ink)" />
        </marker>
        <marker id="nx-arrow-start" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M0,0 L10,5 L0,10 z" fill="var(--scene-ink)" />
        </marker>
        <pattern id="nx-grid" width={U / 2} height={U / 2} patternUnits="userSpaceOnUse">
          <circle cx={1} cy={1} r={1} fill="var(--scene-grid)" />
        </pattern>
      </defs>
      <rect x={b.x - 2000} y={b.y - 2000} width={b.w + 4000} height={b.h + 4000} fill="url(#nx-grid)" />
      {boxes.map(([id, e]) => <BoxEntity key={id} e={e} fresh={fresh.has(id)} />)}
      {Object.entries(scene.links).map(([id, l]) => <LinkView key={id} id={id} l={l} scene={scene} />)}
      <g key={flowKey}>{scene.flows.map((f, i) => <FlowView key={i} f={f} scene={scene} i={i} />)}</g>
      {nodes.map(([id, e]) => <Node key={id} id={id} e={e} fresh={fresh.has(id)} />)}
      {panels.map(([id, e]) => <BoxEntity key={id} e={e} fresh={fresh.has(id)} />)}
    </svg>
  );
}
