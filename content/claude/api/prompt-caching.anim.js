anim("Prompt caching", (a) => {
  const tools = a.box(130, 200, { label: "tools", sub: "stable", color: "green", w: 190, h: 90 });
  const sys = a.box(380, 200, { label: "system", sub: "stable", color: "green", w: 190, h: 90 });
  const hist = a.box(630, 200, { label: "history", sub: "append only", color: "teal", w: 210, h: 90 });
  const bp = a.box(630, 360, { label: "cache breakpoint", sub: "prefix ends here", color: "violet", w: 270, h: 90, size: 22 });
  const q = a.box(950, 200, { label: "user question", sub: "changes every time", color: "orange", w: 260, h: 90, size: 22 });
  const stamp = a.box(380, 420, { label: "Time: 10:02", sub: "changes the prefix", color: "rose", w: 240, h: 90, size: 22 });
  const note = a.text(640, 570, "", { size: 26, mono: true, weight: 700 });
  a.say("The prompt renders in a fixed order: tools, then system, then messages.");
  a.show([tools, sys, hist]);
  a.say("A breakpoint marks where the reusable prefix ends. Put the changing question after it.");
  a.show(bp); a.pulse(bp); a.show(q); a.dim([q]);
  a.show(note); a.set(note, "write 1.25x, then read ~0.1x", { color: "res" });
  a.say("An identical prefix is read back at a fraction of the cost and with less delay.");
  a.pulse([tools, sys, hist]);
  a.say("One changing byte early on, like a timestamp, breaks everything after it.");
  a.show(stamp); a.paint(sys, "rose"); a.dim([hist]); a.set(note, "cache_read_input_tokens: 0", { color: "ping" });
  a.say("Check usage on every request. Zero reads means something in the prefix is changing.");
});
