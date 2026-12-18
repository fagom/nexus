anim("Subgraphs and multi-agent", (a) => {
  const sup = a.box(180, 250, { label: "supervisor", sub: "picks next", color: "violet", w: 240, h: 110 });
  const r = a.box(620, 140, { label: "researcher", sub: "private: 40 messages", color: "teal", w: 270, h: 100 });
  const w = a.box(620, 360, { label: "writer", sub: "private: 6 messages", color: "orange", w: 270, h: 100 });
  const ans = a.box(1060, 250, { label: "answer", color: "green", w: 200 });
  const note = a.text(620, 520, "", { size: 26, mono: true, weight: 700 });
  a.say("A compiled graph is a **node** in a bigger graph. Build and test each part alone.");
  a.show([sup, r, w]); a.show([a.link(sup, r), a.link(sup, w)]);
  a.say("A **supervisor** looks at the state and routes: researcher, writer, or finish.");
  a.send(sup, r, { label: "task" }); a.pulse(r);
  a.say("Workers return control to it, and it decides again.");
  a.send(r, sup, { color: "res", label: "result" }); a.send(sup, w, { label: "task" }); a.pulse(w);
  a.say("Each specialist keeps its own **private state**. The parent sees only shared keys.");
  a.show(note); a.set(note, "parent state: task, findings", { color: "res" });
  a.say("Cap the loops, and give each agent only the tools it needs.");
  a.send(w, sup, { color: "res" }); a.show(ans); a.send(sup, ans, { color: "res" });
});
