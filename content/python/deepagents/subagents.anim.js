anim("Subagents", (a) => {
  const main = a.box(170, 250, { label: "main agent", sub: "context: user chat", color: "violet", w: 250, h: 120 });
  const task = a.box(540, 250, { label: "task", sub: "brief + type", color: "orange", w: 200, h: 100 });
  const sp = a.box(900, 250, { label: "researcher", sub: "own prompt, own tools", color: "teal", w: 270, h: 120 });
  const work = a.text(900, 410, "", { size: 26, mono: true, weight: 700 });
  const rep = a.box(540, 450, { label: "report", sub: "final message only", color: "green", w: 260, h: 100 });
  a.say("A **subagent** is a specialist: a name, a description the main agent reads, and its own prompt.");
  a.show([main, sp]);
  a.say("The main agent delegates with the `task` tool, and writes a **self-contained brief**.");
  a.show(task); a.send(main, task, { label: "brief" }); a.send(task, sp, { label: "brief" });
  a.say("The specialist sees **only the brief**, not the user's conversation.");
  a.show(work); a.set(work, "12 pages read, 4 dead ends", { color: "muted" }); a.pulse(sp);
  a.say("All that work stays inside it. Only the final message comes back.");
  a.show(rep); a.send(sp, rep, { color: "res", label: "result" }); a.send(rep, main, { color: "res" });
  a.say("The parent's context stays small. Files are shared, so large output can go there.");
  a.pulse(main);
});
