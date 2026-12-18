anim("Scores, runs and the baseline arm", (a) => {
  const g = a.box(130, 250, { label: "graders", sub: "weights 1, 2, 1", color: "blue", w: 250, h: 100, size: 24 });
  const run = a.box(520, 250, { label: "run score", sub: "weight passed / total", color: "violet", w: 270, h: 100, size: 22 });
  const cs = a.box(910, 250, { label: "case score", sub: "mean of runs", color: "green", w: 250, h: 100, size: 24 });
  const th = a.box(910, 430, { label: "threshold 1.0", sub: "pass or fail", color: "rose", w: 250, h: 90, size: 22 });
  const wo = a.box(520, 450, { label: "without plugin", sub: "with-only graders left out", color: "orange", w: 310, h: 100, size: 20 });
  const note = a.text(200, 470, "", { size: 26, mono: true, weight: 700 });
  a.say("A run scores the weighted fraction of graders that passed.");
  a.show([g, run]); a.show(a.link(g, run, { arrow: true })); a.pulse(run);
  a.say("A case averages its runs and passes at the threshold, which defaults to 1.0.");
  a.show([cs, th]); a.show([a.link(run, cs, { arrow: true }), a.link(cs, th, { arrow: true })]);
  a.say("The baseline arm runs the same case without the plugin. The delta shows what it adds.");
  a.show(wo); a.show(a.link(run, wo, { arrow: true, dashed: true })); a.show(note); a.set(note, "delta = with - without", { color: "res" });
});
