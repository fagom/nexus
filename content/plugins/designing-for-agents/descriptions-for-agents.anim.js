anim("Descriptions an agent can route on", (a) => {
  const req = a.box(130, 250, { label: "user request", sub: "review my PR", color: "slate", w: 260, h: 100, size: 22 });
  const d1 = a.box(560, 120, { label: "review", sub: "diff, bugs, pull request", color: "green", w: 300, h: 90, size: 22 });
  const d2 = a.box(560, 300, { label: "pr-summary", sub: "summarize pull request", color: "blue", w: 300, h: 90, size: 20 });
  const d3 = a.box(560, 480, { label: "format", sub: "tidy, format code", color: "orange", w: 300, h: 90, size: 22 });
  const pick = a.box(1000, 250, { label: "model picks", sub: "closest description", color: "violet", w: 270, h: 100, size: 22 });
  const note = a.text(560, 585, "", { size: 24, mono: true, weight: 700 });
  a.say("The model sees only names and descriptions when it chooses.");
  a.show([req, d1, d2, d3]); a.show([a.link(req, d1, { arrow: true }), a.link(req, d2, { arrow: true }), a.link(req, d3, { arrow: true })]);
  a.say("Two descriptions that share key terms compete for the same request.");
  a.pulse(d1); a.pulse(d2); a.show(note); a.set(note, "overlap: pull request", { color: "ping" });
  a.say("State what, when and where it stops, then test with a table of requests.");
  a.show(pick); a.show([a.link(d1, pick, { arrow: true })]); a.pulse(pick);
});
