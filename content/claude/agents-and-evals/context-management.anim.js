anim("Context management", (a) => {
  const win = a.zone(60, 80, 640, 470, { label: "context window", color: "blue" });
  const t1 = a.box(190, 190, { label: "tool result 1", sub: "stale", color: "slate", w: 220, h: 70 });
  const t2 = a.box(190, 300, { label: "tool result 2", sub: "stale", color: "slate", w: 220, h: 70 });
  const t3 = a.box(190, 410, { label: "tool result 3", sub: "recent", color: "green", w: 220, h: 70 });
  const sum = a.box(520, 250, { label: "summary", sub: "decisions and state", color: "violet", w: 240, h: 90, size: 22 });
  const mem = a.box(980, 190, { label: "memory files", sub: "outlive the session", color: "orange", w: 280, h: 90, size: 22 });
  const note = a.text(980, 400, "", { size: 24, mono: true, weight: 700 });
  a.say("Every turn re-reads the whole history, and old tool results are most of it.");
  a.show([win, t1, t2, t3]);
  a.say("Context editing clears stale results but keeps each block and its id, so tool pairs stay valid.");
  a.paint(t1, "slate"); a.dim([t1, t2]); a.show(note); a.set(note, "[cleared]", { color: "muted" });
  a.say("Compaction summarises the early history. Cut where a tool result keeps its tool call.");
  a.show(sum); a.pulse(sum); a.set(note, "cut on an assistant message", { color: "res" });
  a.say("Memory keeps facts in files outside the conversation, so they survive a new session.");
  a.show(mem); a.show(a.link(sum, mem, { arrow: true, dashed: true })); a.pulse(mem);
  a.say("Paths come from the model, so reject absolute paths and .. before touching a file.");
  a.set(note, "reject ../ and /etc", { color: "ping" });
});
