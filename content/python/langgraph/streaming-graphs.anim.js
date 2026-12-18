anim("Streaming a graph", (a) => {
  const g = a.box(170, 250, { label: "graph", sub: "3 nodes, 20 s", color: "violet", w: 220, h: 110 });
  const ev = a.box(580, 250, { label: "events", color: "orange", w: 200 });
  const ui = a.box(980, 250, { label: "UI", color: "green", w: 220 });
  const log = a.text(580, 430, "", { size: 28, mono: true, weight: 700 });
  a.say("A graph can run for many seconds. **Streaming** shows progress as it happens.");
  a.show([g, ev, ui]); a.show([a.link(g, ev), a.link(ev, ui)]); a.show(log);
  a.say("`updates` reports each node as it finishes, with what it returned.");
  a.send(g, ev, { color: "data" }); a.send(ev, ui, { color: "data" }); a.set(log, "updates: retrieve done", { color: "res" });
  a.say("`custom`: a node can emit its own events, such as progress counts, while it works.");
  a.send(g, ev, { color: "ping" }); a.send(ev, ui, { color: "ping" }); a.set(log, "custom: 3 of 10 pages", { color: "res" });
  a.say("`messages` streams model tokens one by one, for the typing effect.");
  a.send(g, ev, { color: "req", label: "tok" }); a.send(ev, ui, { color: "req", label: "tok" }); a.set(log, "messages: 'Within 7 d…'", { color: "res" });
  a.say("Ask for several modes at once and branch on each chunk's `type`.");
  a.pulse(ev);
  a.say("Filter tokens to the answer node, so a router's output never reaches the screen.");
  a.paint(ui, "teal");
});
