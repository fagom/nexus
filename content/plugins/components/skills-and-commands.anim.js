anim("Skills and commands", (a) => {
  const ctx = a.box(130, 250, { label: "context every turn", sub: "names + descriptions", color: "blue", w: 300, h: 110, size: 22 });
  const task = a.box(560, 110, { label: "user task", sub: "review my PR", color: "slate", w: 250, h: 80 });
  const match = a.box(560, 250, { label: "description matches?", sub: "what + when to use", color: "violet", w: 290, h: 100, size: 22 });
  const body = a.box(1000, 250, { label: "SKILL.md body loads", sub: "then bundled files", color: "green", w: 280, h: 100, size: 22 });
  const cmd = a.box(560, 450, { label: "commands map", sub: "source XOR content", color: "orange", w: 290, h: 100, size: 22 });
  const note = a.text(900, 470, "", { size: 24, mono: true, weight: 700 });
  a.say("Claude always sees each skill's name and description. That is the standing cost.");
  a.show(ctx); a.pulse(ctx);
  a.say("When a task matches the description, the body loads. So the description must say when to use it.");
  a.show([task, match]); a.show([a.link(task, match, { arrow: true }), a.link(ctx, match, { arrow: true })]); a.pulse(match);
  a.show(body); a.show(a.link(match, body, { arrow: true }));
  a.say("Commands can live in the manifest, with exactly one of source or content.");
  a.show(cmd);
  a.say("Manifest paths add for skills, hooks and servers. For commands and agents they replace the default.");
  a.show(note); a.set(note, "agents: ./x  => agents/ not scanned", { color: "ping" });
});
