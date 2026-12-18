anim("Graders for plugins", (a) => {
  const run = a.box(130, 250, { label: "one run", sub: "trace + last message + files", color: "slate", w: 290, h: 110, size: 22 });
  const rx = a.box(580, 100, { label: "regex", sub: "last message", color: "green", w: 250, h: 80, size: 24 });
  const tu = a.box(580, 230, { label: "tool_used / tool_order", sub: "the trace", color: "blue", w: 300, h: 80, size: 20 });
  const fe = a.box(580, 360, { label: "file_exists", sub: "created in the run", color: "teal", w: 270, h: 80, size: 22 });
  const jd = a.box(580, 490, { label: "llm / baseline", sub: "costs model calls", color: "orange", w: 290, h: 80, size: 22 });
  const sc = a.box(1020, 300, { label: "weighted score", sub: "with reasons", color: "violet", w: 270, h: 110, size: 22 });
  a.say("A run produces a trace, a last message and files. Graders read them.");
  a.show(run); a.pulse(run);
  a.say("Deterministic graders are cheap and explain themselves with a reason.");
  a.show([rx, tu, fe]); a.show([a.link(run, rx, { arrow: true }), a.link(run, tu, { arrow: true }), a.link(run, fe, { arrow: true })]);
  a.say("A model judge handles meaning, at a cost per run, and must be calibrated.");
  a.show(jd); a.show(a.link(run, jd, { arrow: true, dashed: true })); a.pulse(jd);
  a.show(sc); a.show([a.link(rx, sc, { arrow: true }), a.link(tu, sc, { arrow: true }), a.link(fe, sc, { arrow: true }), a.link(jd, sc, { arrow: true })]);
});
