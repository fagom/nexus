anim("Headless runs and CI", (a) => {
  const ci = a.box(130, 250, { label: "CI job", sub: "pull request opened", color: "slate", w: 230, h: 90 });
  const cmd = a.box(480, 250, { label: "claude -p", sub: "narrow tools, budget", color: "orange", w: 260, h: 100 });
  const out = a.box(850, 150, { label: "JSON result", sub: "result, is_error, cost", color: "violet", w: 280, h: 90, size: 22 });
  const gate = a.box(850, 370, { label: "judge_run", sub: "exit code AND is_error", color: "green", w: 280, h: 90, size: 22 });
  const tests = a.box(1130, 560, { label: "tests decide", sub: "not the model", color: "blue", w: 260, h: 80, size: 22 });
  const note = a.text(560, 580, "", { size: 26, mono: true, weight: 700 });
  a.say("With -p, Claude Code runs one prompt and exits. Nobody is there to answer a permission prompt.");
  a.show([ci, cmd]); a.show(a.link(ci, cmd, { arrow: true })); a.pulse(cmd);
  a.say("So tools, mode and budget are decided up front, and the command is built as an argument list.");
  a.show(note); a.set(note, "--allowedTools  --max-budget-usd", { color: "res" });
  a.say("The result is JSON. Exit code 0 is not enough: is_error can be true while subtype says success.");
  a.show(out); a.show(a.link(cmd, out, { arrow: true })); a.show(gate); a.show(a.link(out, gate, { arrow: true })); a.pulse(gate);
  a.say("Treat everything the model reads as untrusted, and let deterministic tests make the real decision.");
  a.show(tests); a.show(a.link(gate, tests, { arrow: true })); a.set(note, "model proposes, tests decide", { color: "ping" });
});
