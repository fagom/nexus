anim("Skill trigger evals", (a) => {
  const cs = a.box(130, 250, { label: "evals/case/", sub: "prompt.md + graders/", color: "blue", w: 290, h: 110, size: 22 });
  const run = a.box(560, 250, { label: "claude plugin eval", sub: "runs it 3 times", color: "violet", w: 290, h: 110, size: 22 });
  const tr = a.box(1000, 130, { label: "trace", sub: "Skill(demo-tools:review)", color: "green", w: 310, h: 90, size: 20 });
  const gr = a.box(1000, 330, { label: "tool_used grader", sub: "min 1 / max 0", color: "orange", w: 300, h: 100, size: 22 });
  const rate = a.text(560, 470, "", { size: 26, mono: true, weight: 700 });
  a.say("A case is a prompt and its graders. A malformed one fails at load, before any model call.");
  a.show([cs, run]); a.show(a.link(cs, run, { arrow: true })); a.pulse(cs);
  a.say("Each run is a real session. When a skill is used, a Skill call appears in the trace.");
  a.show(tr); a.show(a.link(run, tr, { arrow: true }));
  a.show(gr); a.show(a.link(tr, gr, { arrow: true })); a.pulse(gr);
  a.say("Judge routing by a rate over several runs, with should-fire and should-not-fire rows.");
  a.show(rate); a.set(rate, "fired 4 of 5 runs = 0.8", { color: "res" });
});
