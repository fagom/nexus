anim("Regression gates", (a) => {
  const base = a.box(130, 200, { label: "baseline run", sub: "stored results", color: "slate", w: 250, h: 100, size: 22 });
  const cand = a.box(130, 420, { label: "candidate run", sub: "same cases", color: "blue", w: 250, h: 100, size: 22 });
  const cmp = a.box(560, 310, { label: "compare by case id", sub: "regressions and fixes", color: "violet", w: 300, h: 110, size: 22 });
  const r1 = a.box(980, 140, { label: "tolerance", sub: "drop > noise?", color: "orange", w: 240, h: 80 });
  const r2 = a.box(980, 310, { label: "must-pass", sub: "any failure blocks", color: "rose", w: 240, h: 80 });
  const r3 = a.box(980, 480, { label: "cost", sub: "up more than 20%?", color: "yellow", w: 240, h: 80 });
  const note = a.text(560, 560, "", { size: 26, mono: true, weight: 700 });
  a.say("Run the baseline and the candidate on the same cases and grade both.");
  a.show([base, cand]);
  a.say("Compare per case, not just averages: a change can fix five cases and break five others.");
  a.show(cmp); a.show([a.link(base, cmp, { arrow: true }), a.link(cand, cmp, { arrow: true })]); a.pulse(cmp);
  a.say("Three rules decide: a tolerance chosen from measured noise, must-pass cases, and a cost limit.");
  a.show([r1, r2, r3]); a.show([a.link(cmp, r1, { arrow: true }), a.link(cmp, r2, { arrow: true }), a.link(cmp, r3, { arrow: true })]);
  a.say("Run the baseline several times to find flaky cases. Never retry until green.");
  a.show(note); a.set(note, "pass / fail / flaky", { color: "res" });
  a.pulse(r2);
});
