anim("Eval datasets and graders", (a) => {
  const cases = a.box(130, 230, { label: "cases", sub: "real, reviewed, deduplicated", color: "blue", w: 280, h: 100, size: 22 });
  const app = a.box(520, 230, { label: "your app", sub: "runs each input", color: "violet", w: 240, h: 100 });
  const grade = a.box(900, 130, { label: "deterministic grader", sub: "exact, contains, regex, tests", color: "green", w: 320, h: 90, size: 20 });
  const judge = a.box(900, 340, { label: "model judge", sub: "for what code cannot see", color: "orange", w: 320, h: 90, size: 22 });
  const human = a.box(900, 520, { label: "human labels", sub: "cohen's kappa", color: "rose", w: 320, h: 90, size: 22 });
  const note = a.text(400, 520, "", { size: 26, mono: true, weight: 700 });
  a.say("An eval is cases, a runner and a grader. Cases come from real inputs and real failures.");
  a.show([cases, app]); a.show(a.link(cases, app, { arrow: true })); a.pulse(cases);
  a.say("Use the cheapest check that can tell right from wrong, and return a reason with every verdict.");
  a.show(grade); a.show(a.link(app, grade, { arrow: true }));
  a.say("For quality that code cannot check, a model judge with a clear rubric and a structured verdict.");
  a.show(judge); a.show(a.link(app, judge, { arrow: true })); a.pulse(judge);
  a.say("Trust the judge only after comparing it with people, using chance-corrected agreement.");
  a.show(human); a.show(a.link(judge, human, { arrow: true, dashed: true })); a.pulse(human);
  a.show(note); a.set(note, "always-pass judge: 90% agree, kappa 0", { color: "ping" });
});
