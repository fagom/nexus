anim("Skills", (a) => {
  const file = a.box(150, 150, { label: "SKILL.md", sub: "front matter + body", color: "violet", w: 250, h: 90 });
  const desc = a.box(560, 150, { label: "description", sub: "always in context", color: "blue", w: 260, h: 90 });
  const task = a.box(560, 330, { label: "your request", sub: "review this migration", color: "slate", w: 270, h: 90 });
  const body = a.box(980, 240, { label: "body loaded", sub: "only when it matches", color: "green", w: 270, h: 90 });
  const user = a.box(150, 400, { label: "/deploy staging", sub: "you type the name", color: "orange", w: 270, h: 90, size: 22 });
  const lock = a.box(980, 430, { label: "disable-model-invocation", sub: "Claude cannot start it", color: "rose", w: 330, h: 90, size: 20 });
  const note = a.text(640, 560, "", { size: 26, mono: true, weight: 700 });
  a.say("A skill is a folder with a `SKILL.md`. Only its short description is always in context.");
  a.show([file, desc]); a.show(a.link(file, desc, { arrow: true }));
  a.say("When your request matches the description, Claude loads the full body. Not before.");
  a.show(task); a.show(a.link(desc, body, { arrow: true })); a.show(body); a.pulse(body); a.dim([task]);
  a.say("You can also start a skill yourself by beginning a message with its name.");
  a.show(user); a.show(a.link(user, body, { arrow: true }));
  a.say("For skills with side effects, switch off model invocation so only you can start them.");
  a.show(lock); a.show(note); a.set(note, "deploy, release, delete: user only", { color: "ping" });
  a.say("`allowed-tools` pre-approves a few tools while the skill runs, and clears afterwards.");
  a.set(note, "allowed-tools: Bash(git commit *)", { color: "res" });
});
