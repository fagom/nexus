anim("Plugin eval gates in CI", (a) => {
  const pr = a.box(110, 250, { label: "pull request", sub: "smoke cases", color: "slate", w: 250, h: 100, size: 24 });
  const run = a.box(480, 250, { label: "claude plugin eval", sub: "pinned model, cost cap", color: "violet", w: 300, h: 110, size: 22 });
  const code = a.box(880, 130, { label: "exit code", sub: "0 / 1 / 2", color: "green", w: 230, h: 90, size: 24 });
  const json = a.box(880, 330, { label: "aggregate-result.json", sub: "scores, deltas, cost", color: "blue", w: 330, h: 100, size: 20 });
  const gate = a.box(500, 500, { label: "compare to main by case", sub: "regressions, must-pass, cost", color: "rose", w: 380, h: 100, size: 20 });
  a.say("CI runs the suite headless with a pinned model and a hard cost ceiling.");
  a.show([pr, run]); a.show(a.link(pr, run, { arrow: true })); a.pulse(run);
  a.say("The exit code says pass, fail or partial. A partial result is never a pass.");
  a.show(code); a.show(a.link(run, code, { arrow: true }));
  a.show(json); a.show(a.link(run, json, { arrow: true }));
  a.say("The gate compares per case with the baseline from main, because totals hide swaps.");
  a.show(gate); a.show([a.link(json, gate, { arrow: true })]); a.pulse(gate);
});
