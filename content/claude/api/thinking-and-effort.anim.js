anim("Thinking and effort", (a) => {
  const req = a.box(140, 200, { label: "request", sub: "thinking: adaptive", color: "blue", w: 260, h: 100, size: 22 });
  const eff = a.box(140, 400, { label: "effort", sub: "output_config.effort", color: "orange", w: 260, h: 100, size: 22 });
  const think = a.box(620, 200, { label: "thinking block", sub: "billed as output", color: "violet", w: 280, h: 100, size: 22 });
  const text = a.box(620, 400, { label: "text block", sub: "the answer", color: "green", w: 260, h: 100, size: 22 });
  const table = a.box(1040, 300, { label: "your eval table", sub: "quality, cost, latency", color: "teal", w: 290, h: 110, size: 22 });
  const note = a.text(640, 570, "", { size: 26, mono: true, weight: 700 });
  a.say("Adaptive thinking lets the model decide when to reason. Effort sets how thorough it is.");
  a.show([req, eff]); a.pulse(eff);
  a.say("The reply carries thinking blocks before the text. Display decides if you see a summary or nothing.");
  a.show(think); a.show(a.link(req, think, { arrow: true })); a.show(text); a.show(a.link(think, text, { arrow: true }));
  a.show(note); a.set(note, "billed as output, counts toward max_tokens", { color: "res" });
  a.say("Pass thinking blocks back unchanged when you continue a tool conversation.");
  a.pulse(think);
  a.say("Pick the level by measuring: the cheapest one that meets your quality bar, per route.");
  a.show(table); a.show(a.link(eff, table, { arrow: true, dashed: true })); a.pulse(table);
  a.set(note, "cheapest level that meets the bar", { color: "ping" });
});
