/* A small kit for lesson animations. An animation is one call: anim("Title", a => { ... }).
   The builder records keyframes on a single timeline, then turns them into Web Animations of the same length,
   so any moment can be shown by setting currentTime (which is how the HyperFrames player seeks). */
(() => {
  const NS = "http://www.w3.org/2000/svg";
  const W = 1280, H = 720;
  document.documentElement.dataset.theme = new URLSearchParams(location.search).get("theme") || "dark";
  const color = (c) => (c ? (c.startsWith("#") || c.startsWith("var(") || c === "none" || c === "transparent" ? c : `var(--${c})`) : c);
  const el = (tag, attrs = {}, parent) => {
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) if (v !== undefined) n.setAttribute(k, v);
    if (parent) parent.appendChild(n);
    return n;
  };

  window.anim = (title, script) => {
    const root = document.getElementById("root");
    const svg = el("svg", { width: W, height: H, viewBox: `0 0 ${W} ${H}` }, root);
    const layers = { back: el("g", {}, svg), links: el("g", {}, svg), main: el("g", {}, svg), top: el("g", {}, svg) };
    const tracks = new Map(); // node -> prop -> [{t, v}]
    const says = [];
    let now = 0, end = 0, parallel = null;

    const track = (node, prop, initial) => {
      let props = tracks.get(node);
      if (!props) tracks.set(node, (props = {}));
      return (props[prop] ||= [{ t: 0, v: initial }]);
    };
    /* Change one property from its current value to `v`, starting at `at`. */
    const tween = (node, prop, v, dur, at, initial) => {
      const k = track(node, prop, initial);
      const last = k[k.length - 1];
      const start = Math.max(at, last.t);
      k.push({ t: start, v: last.v }, { t: start + Math.max(0.01, dur), v });
      end = Math.max(end, start + dur);
    };
    const value = (node, prop, initial) => { const k = tracks.get(node)?.[prop]; return k ? k[k.length - 1].v : initial; };
    /* Run `fn(start)` at the cursor and advance it, or keep the cursor still inside all(). */
    const step = (dur, fn) => {
      const start = parallel ? parallel.start : now;
      fn(start);
      if (parallel) parallel.end = Math.max(parallel.end, start + dur);
      else now = start + dur;
    };

    const handle = (g, main, x, y, w, h) => ({ g, main, x, y, w, h, label: g.querySelector("text") });
    const place = (g, x, y) => track(g, "transform", [x, y, 1]);
    const group = (x, y, on, layer = "main") => {
      const g = el("g", {}, layers[layer]);
      place(g, x, y);
      track(g, "opacity", on ? 1 : 0);
      return g;
    };
    const textNode = (parent, s, { size = 24, color: c = "ink", weight = 500, anchor = "middle", mono = false, y = 0, x = 0 } = {}) => {
      const t = el("text", { x, y, "text-anchor": anchor, "dominant-baseline": "central", "font-size": size, "font-weight": weight, class: mono ? "mono" : undefined }, parent);
      t.style.fill = color(c);
      t.textContent = s;
      return t;
    };
    const list = (x) => (Array.isArray(x) ? x.flat() : [x]);
    const pos = (p) => (Array.isArray(p) ? { x: p[0], y: p[1], w: 0, h: 0 } : p);
    /* The point on the edge of a shape, on the way towards `to`. */
    const edge = (from, to, pad = 6) => {
      const dx = to.x - from.x, dy = to.y - from.y, len = Math.hypot(dx, dy) || 1;
      const t = from.w ? Math.min((from.w / 2 + pad) / Math.abs(dx || 1e-9), (from.h / 2 + pad) / Math.abs(dy || 1e-9), 0.45) : 0;
      return [from.x + dx * t, from.y + dy * t];
    };

    const a = {
      W, H,
      /* Caption for the next beat. The previous one stays long enough to be read. */
      say(text) {
        const prev = says[says.length - 1];
        if (prev) now = Math.max(now, prev.t + Math.max(3, prev.words / 2.6 + 0.8));
        says.push({ t: now, text, words: text.split(/\s+/).length });
        now += 0.5;
      },
      wait(s) { now += s; },
      /* Hold until the current caption has had time to be read; use before clearing the screen. */
      read() { const prev = says[says.length - 1]; if (prev) now = Math.max(now, prev.t + Math.max(3, prev.words / 2.6 + 0.8)); },
      get time() { return now; },
      all(fn) {
        const outer = parallel;
        parallel = { start: outer ? outer.start : now, end: now };
        fn();
        const done = parallel.end;
        parallel = outer;
        if (parallel) parallel.end = Math.max(parallel.end, done); else now = Math.max(now, done);
      },

      /* A card (or database cylinder, or circle) centred on x,y. Hidden until shown unless on:true. */
      box(x, y, { label = "", sub = "", color: c = "blue", w = 170, h = 84, shape = "box", on = false, size = 24, layer } = {}) {
        const g = group(x, y, on, layer);
        let main;
        if (shape === "circle") main = el("circle", { r: w / 2 }, g);
        else if (shape === "db") {
          main = el("path", { d: `M${-w / 2},${-h / 2 + 12} a${w / 2},12 0 0 1 ${w},0 v${h - 24} a${w / 2},12 0 0 1 ${-w},0 z` }, g);
          el("path", { d: `M${-w / 2},${-h / 2 + 12} a${w / 2},12 0 0 0 ${w},0`, fill: "none", stroke: "var(--ink)", "stroke-width": 2 }, g);
        } else main = el("rect", { x: -w / 2, y: -h / 2, width: w, height: h, rx: 14 }, g);
        main.style.fill = color(c);
        main.style.stroke = "var(--ink)";
        main.setAttribute("stroke-width", 2);
        track(main, "fill", color(c));
        const dy = shape === "db" ? 6 : 0;
        if (label) textNode(g, label, { size, weight: 700, y: (sub ? -size * 0.5 : 0) + dy });
        if (sub) textNode(g, sub, { size: Math.round(size * 0.75), y: size * 0.65 + dy, mono: true });
        return handle(g, main, x, y, w, shape === "circle" ? w : h);
      },
      /* Free text. */
      text(x, y, s, opts = {}) {
        const g = group(x, y, opts.on ?? false, opts.layer);
        const t = textNode(g, s, opts);
        return handle(g, t, x, y, 0, 0);
      },
      /* Replace the (first) text of a box or text, with a cross-fade. */
      set(thing, s, { color: c } = {}) {
        // An empty box has no text yet: make one.
        const old = thing.label || (thing.label = textNode(thing.g, "", { size: 24, weight: 700 }));
        const next = old.cloneNode(false);
        next.textContent = s;
        if (c) next.style.fill = color(c);
        old.parentNode.appendChild(next);
        step(0.3, (t) => { tween(old, "opacity", 0, 0.15, t, 1); tween(next, "opacity", 1, 0.25, t + 0.1, 0); });
        thing.label = next;
      },
      /* A horizontal bar, `width` px when full, starting at x. grow() sets how full it is (0 to 1). */
      bar(x, y, width, { color: c = "req", h = 34, value = 0, on = false, label = "" } = {}) {
        const g = group(x, y, on);
        const back = el("rect", { x: 0, y: -h / 2, width, height: h, rx: 8 }, g);
        back.style.fill = "var(--grid)";
        const main = el("rect", { x: 0, y: -h / 2, height: h, rx: 8 }, g);
        main.style.fill = color(c);
        track(main, "width", `${width * value}px`);
        track(main, "fill", color(c));
        if (label) textNode(g, label, { size: 22, color: "muted", anchor: "end", x: -16 });
        return { ...handle(g, main, x, y, 0, h), width, label: g.querySelector("text") };
      },
      grow(bar, value, { dur = 0.8 } = {}) {
        step(dur, (t) => tween(bar.main, "width", `${bar.width * value}px`, dur, t, "0px"));
      },
      /* A table of cells; returns rows of handles: grid[r][c]. */
      grid(x, y, rows, { w = 70, h = 52, gap = 6, color: c = "card", on = false, size = 22 } = {}) {
        return rows.map((row, r) => row.map((v, col) => a.box(x + col * (w + gap), y + r * (h + gap), { label: String(v) || " ", color: c, w, h, on, size })));
      },
      /* A dashed zone or plain rectangle behind things. */
      zone(x, y, w, h, label, { color: c = "slate", on = false } = {}) {
        const g = group(x, y, on, "back");
        const r = el("rect", { x: -w / 2, y: -h / 2, width: w, height: h, rx: 18, "stroke-width": 2, "stroke-dasharray": "8 7" }, g);
        r.style.fill = color(c); r.style.fillOpacity = 0.28; r.style.stroke = "var(--muted)";
        if (label) textNode(g, label, { size: 19, weight: 700, color: "muted", anchor: "start", x: -w / 2 + 16, y: -h / 2 + 22 });
        return handle(g, r, x, y, w, h);
      },
      ring(x, y, r, { on = false } = {}) {
        const g = group(x, y, on, "back");
        const c = el("circle", { r, fill: "none", "stroke-width": 3 }, g);
        c.style.stroke = "var(--muted)";
        return { ...handle(g, c, x, y, 0, 0), r, at: (deg, rr = r) => [x + rr * Math.sin((deg * Math.PI) / 180), y - rr * Math.cos((deg * Math.PI) / 180)] };
      },
      dot(x, y, { color: c = "req", r = 13, label = "", on = false, dx = 0, dy = -28, size = 20 } = {}) {
        const g = group(x, y, on, "top");
        const main = el("circle", { r, "stroke-width": 2.5 }, g);
        main.style.fill = color(c); main.style.stroke = "var(--bg)";
        track(main, "fill", color(c));
        if (label) textNode(g, label, { size, weight: 700, x: dx, y: dy, mono: true });
        return handle(g, main, x, y, r * 2, r * 2);
      },
      /* A line between two shapes or points, ending at their edges. */
      link(from, to, { color: c = "muted", dashed = false, arrow = true, on = false, label = "", width = 2.5 } = {}) {
        const p = pos(from), q = pos(to);
        const [x1, y1] = edge(p, q), [x2, y2] = edge(q, p);
        const g = el("g", {}, layers.links);
        track(g, "opacity", on ? 1 : 0);
        const line = el("line", { x1, y1, x2, y2, "stroke-width": width, "stroke-dasharray": dashed ? "8 7" : undefined }, g);
        line.style.stroke = color(c);
        track(line, "stroke", color(c));
        if (arrow) {
          const ang = Math.atan2(y2 - y1, x2 - x1), s = 11;
          const head = el("path", { d: `M${x2},${y2} L${x2 - s * Math.cos(ang - 0.45)},${y2 - s * Math.sin(ang - 0.45)} L${x2 - s * Math.cos(ang + 0.45)},${y2 - s * Math.sin(ang + 0.45)} z` }, g);
          head.style.fill = color(c);
          track(head, "fill", color(c));
          line.head = head;
        }
        if (label) textNode(g, label, { size: 18, color: "muted", x: (x1 + x2) / 2, y: (y1 + y2) / 2 - 16, mono: true });
        return { g, main: line, x: (x1 + x2) / 2, y: (y1 + y2) / 2, w: 0, h: 0 };
      },
      /* A row (or column) of cells, as for arrays, queues and logs. */
      cells(x, y, values, { w = 72, h = 66, gap = 8, color: c = "card", on = false, size = 26, vertical = false, index = false } = {}) {
        const items = values.map((v, i) => {
          const cx = vertical ? x : x + i * (w + gap), cy = vertical ? y + i * (h + gap) : y;
          const box = a.box(cx, cy, { label: String(v), color: c, w, h, on, size });
          if (index) textNode(box.g, String(i), { size: 17, color: "muted", y: h / 2 + 30, mono: true });
          return box;
        });
        items.at_ = (i) => [vertical ? x : x + i * (w + gap), vertical ? y + i * (h + gap) : y];
        return items;
      },

      show(things, { dur = 0.5, stagger = 0.08 } = {}) {
        const all = list(things);
        step(dur + stagger * (all.length - 1), (t) => all.forEach((e, i) => tween(e.g, "opacity", 1, dur, t + i * stagger, 0)));
      },
      hide(things, { dur = 0.4 } = {}) {
        step(dur, (t) => list(things).forEach((e) => tween(e.g, "opacity", 0, dur, t, 1)));
      },
      dim(things, { to = 0.25, dur = 0.4 } = {}) {
        step(dur, (t) => list(things).forEach((e) => tween(e.g, "opacity", to, dur, t, 1)));
      },
      move(thing, x, y, { dur = 0.8 } = {}) {
        step(dur, (t) => tween(thing.g, "transform", [x, y, value(thing.g, "transform", [thing.x, thing.y, 1])[2]], dur, t, [thing.x, thing.y, 1]));
        thing.x = x; thing.y = y;
      },
      paint(things, c, { dur = 0.35 } = {}) {
        step(dur, (t) => list(things).forEach((e) => {
          const prop = e.main.tagName === "line" ? "stroke" : "fill";
          if (e.main.tagName === "text") return void tween(e.main, "fill", color(c), dur, t, e.main.style.fill);
          tween(e.main, prop, color(c), dur, t, e.main.style[prop]);
          if (e.main.head) tween(e.main.head, "fill", color(c), dur, t, e.main.head.style.fill);
        }));
      },
      pulse(things, { dur = 0.7 } = {}) {
        step(dur, (t) => list(things).forEach((e) => {
          const [x, y] = value(e.g, "transform", [e.x, e.y, 1]);
          tween(e.g, "transform", [x, y, 1.16], dur / 2, t, [x, y, 1]);
          tween(e.g, "transform", [x, y, 1], dur / 2, t + dur / 2, [x, y, 1]);
        }));
      },
      /* A packet travelling from one shape or point to another, then disappearing. */
      send(from, to, { color: c = "req", label = "", dur = 1, r = 11, keep = false } = {}) {
        const p = pos(from), q = pos(to);
        const [x1, y1] = edge(p, q, 0), [x2, y2] = edge(q, p, 0);
        const packet = a.dot(x1, y1, { color: c, r, label, dy: -24 });
        step(dur, (t) => {
          tween(packet.g, "opacity", 1, 0.05, t, 0);
          tween(packet.g, "transform", [x2, y2, 1], dur, t, [x1, y1, 1]);
          if (!keep) tween(packet.g, "opacity", 0, 0.15, t + dur, 1);
        });
        packet.x = x2; packet.y = y2;
        return packet;
      },
    };

    const heading = document.createElement("div");
    heading.className = "title";
    heading.textContent = title;
    root.appendChild(heading);
    script(a);

    const last = says[says.length - 1];
    const duration = Math.ceil(Math.max(end, now, last ? last.t + last.words / 2.6 + 1.5 : 0) + 1);
    const captions = document.createElement("div");
    captions.className = "captions";
    root.appendChild(captions);
    says.forEach((s, i) => {
      const d = document.createElement("div");
      d.className = "caption";
      const span = document.createElement("span");
      // **bold** and `code` are the only markup a caption can use.
      s.text.split(/(\*\*[^*]+\*\*|`[^`]+`)/).forEach((part) => {
        const tag = part.startsWith("**") ? "b" : part.startsWith("`") ? "code" : null;
        const text = tag === "b" ? part.slice(2, -2) : tag ? part.slice(1, -1) : part;
        span.appendChild(tag ? Object.assign(document.createElement(tag), { textContent: text }) : document.createTextNode(text));
      });
      d.appendChild(span);
      captions.appendChild(d);
      const next = says[i + 1];
      track(d, "opacity", i === 0 ? 1 : 0);
      if (i > 0) tween(d, "opacity", 1, 0.3, s.t, 0);
      if (next) tween(d, "opacity", 0, 0.25, next.t - 0.25, 0);
    });

    const css = (prop, v) => (prop === "transform" ? `translate(${v[0]}px, ${v[1]}px) scale(${v[2]})` : v);
    for (const [node, props] of tracks) {
      for (const [prop, keys] of Object.entries(props)) {
        node.style[prop] = css(prop, keys[0].v);
        if (keys.length === 1) continue;
        const frames = [...keys, { t: duration, v: keys[keys.length - 1].v }]
          .map((k) => ({ offset: Math.min(1, k.t / duration), [prop]: css(prop, k.v), easing: "cubic-bezier(.4,0,.2,1)" }));
        node.animate(frames, { duration: duration * 1000, fill: "both" }).pause();
      }
    }
    Object.assign(root.dataset, { compositionId: "main", start: "0", duration: String(duration), width: String(W), height: String(H) });
  };
})();
