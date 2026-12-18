anim("Evals", (a) => {
  const cases = a.cells(150, 130, ["q1", "q2", "q3", "q4"], { color: "blue", w: 100 });
  const sys = a.box(300, 300, { label: "system under test", color: "violet", w: 280, h: 90 });
  const sc = a.box(700, 300, { label: "scorers", sub: "code first, then a judge", color: "orange", w: 300, h: 100 });
  const rep = a.box(1050, 300, { label: "report", sub: "newly failing: q3", color: "rose", w: 280, h: 100 });
  const gate = a.box(700, 470, { label: "gate in CI", sub: "regressions block", color: "green", w: 300, h: 90 });
  a.say("An **eval** is a fixed set of cases, each an input and what a good answer looks like.");
  a.show(cases);
  a.say("Run every case through the system. An exception counts as a **failure**, not a crash.");
  a.show(sys); a.show(sc); a.send(cases[0], sys); a.send(sys, sc);
  a.say("Score with code first: exact match, patterns, schema, tool choice. A judge model only where code cannot.");
  a.pulse(sc); a.paint(cases[2], "rose"); a.paint([cases[0], cases[1], cases[3]], "green");
  a.say("The report names the failing cases, and especially the ones that **used to pass**.");
  a.show(rep); a.show(a.link(sc, rep)); a.pulse(rep);
  a.say("Run it on every prompt or model change. A regression blocks the release.");
  a.show(gate); a.show(a.link(rep, gate, { dashed: true }));
});
