anim("Hooks", (a) => {
  const call = a.box(140, 240, { label: "tool call", sub: "Edit db/applied/0042.sql", color: "blue", w: 270, h: 100, size: 22 });
  const hook = a.box(520, 240, { label: "PreToolUse hook", sub: "your script, reads JSON", color: "orange", w: 270, h: 100, size: 22 });
  const ok = a.box(930, 130, { label: "exit 0", sub: "tool runs", color: "green", w: 220, h: 80 });
  const no = a.box(930, 280, { label: "exit 2 + stderr", sub: "blocked, reason to Claude", color: "rose", w: 300, h: 90, size: 20 });
  const bad = a.box(930, 440, { label: "exit 1", sub: "non-blocking: tool runs", color: "yellow", w: 280, h: 90, size: 20 });
  const note = a.text(640, 570, "", { size: 26, mono: true, weight: 700 });
  a.say("Before Claude edits a file, the harness runs your hook and sends it the event as JSON.");
  a.show([call, hook]); a.show(a.link(call, hook, { arrow: true })); a.pulse(hook);
  a.say("Exit 0 means carry on. Any JSON printed is applied.");
  a.show(ok); a.show(a.link(hook, ok, { arrow: true }));
  a.say("Exit 2 blocks. Your stderr goes back to the model as the reason, so it can adjust.");
  a.show(no); a.show(a.link(hook, no, { arrow: true })); a.pulse(no);
  a.say("Careful: any other code, like exit 1, is only a warning. The tool still runs.");
  a.show(bad); a.show(a.link(hook, bad, { arrow: true, dashed: true })); a.pulse(bad);
  a.show(note); a.set(note, "to enforce a policy: exit 2", { color: "ping" });
  a.say("Several hooks can match. The strictest wins: deny, defer, ask, allow.");
  a.set(note, "deny > defer > ask > allow", { color: "res" });
});
