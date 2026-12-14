anim("Event sourcing and CQRS", (a) => {
  const cmd = a.box(120, 190, { label: "command", color: "slate", w: 170 });
  const log = a.text(330, 110, "event log (append only)", { size: 24, color: "muted", anchor: "start" });
  const events = ["+100", "−30", "+50", "−20"].map((v, i) => a.box(370 + i * 140, 190, { label: v, color: "orange", w: 120, h: 70 }));
  const bal = a.box(420, 450, { label: "balance view", sub: "0", color: "green", w: 250, h: 100 });
  const hist = a.box(890, 450, { label: "statement view", sub: "0 entries", color: "teal", w: 260, h: 100 });
  const vb = { g: bal.g, label: bal.g.querySelectorAll("text")[1] }, vh = { g: hist.g, label: hist.g.querySelectorAll("text")[1] };
  a.say("Instead of overwriting a balance, store **every change as an event**. The log is the source of truth.");
  a.show([cmd, log]);
  a.show([bal, hist]);
  let sum = 0;
  ["+100", "−30", "+50"].forEach((v, i) => {
    a.send(cmd, events[i], { label: v, dur: 0.6 }); a.show(events[i], { dur: 0.2 });
    sum += Number(v.replace("−", "-"));
    a.all(() => { a.send(events[i], bal, { color: "data", dur: 0.7 }); a.send(events[i], hist, { color: "data", dur: 0.7 }); });
    a.all(() => { a.set(vb, String(sum)); a.set(vh, `${i + 1} entries`); });
  });
  a.say("**CQRS** separates writing from reading: each query gets its own view, built from the events.");
  a.pulse([bal, hist]);
  a.say("Views update **a moment later**, so a read just after a write may be stale.");
  a.send(cmd, events[3], { label: "−20" }); a.show(events[3]);
  a.pulse(bal);
  a.send(events[3], bal, { color: "data", dur: 1.5 }); a.set(vb, "100");
  a.say("A bug in a view? Delete it and **replay the events** to rebuild it correctly.");
  a.all(() => { a.set(vb, "rebuilding…", { color: "ping" }); a.paint(bal, "rose"); });
  events.forEach((e) => a.send(e, bal, { color: "data", dur: 0.5 }));
  a.paint(bal, "green"); a.set(vb, "100", { color: "res" });
});
