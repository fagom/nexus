anim("Settings and scopes", (a) => {
  const user = a.box(150, 470, { label: "user", sub: "~/.claude/settings.json", color: "slate", w: 250, h: 80, size: 22 });
  const proj = a.box(150, 350, { label: "project", sub: ".claude/settings.json", color: "green", w: 250, h: 80, size: 22 });
  const local = a.box(150, 230, { label: "project local", sub: "settings.local.json", color: "orange", w: 250, h: 80, size: 22 });
  const cli = a.box(150, 110, { label: "command line", sub: "--settings", color: "blue", w: 250, h: 80 });
  const managed = a.box(560, 110, { label: "managed", sub: "organisation, wins", color: "rose", w: 250, h: 80 });
  const merged = a.box(850, 300, { label: "effective settings", sub: "scalars: highest wins", color: "violet", w: 330, h: 110, size: 22 });
  const note = a.text(640, 590, "", { size: 26, mono: true, weight: 700 });
  a.say("Settings come from layers. Lower boxes are weaker: user, then project, then local, then the command line.");
  a.show([user, proj, local, cli]);
  a.say("Managed settings from your organisation sit on top of everything.");
  a.show(managed);
  a.say("They merge: a scalar takes the highest layer, but lists such as allow rules combine.");
  a.show(merged); a.show([a.link(user, merged, { arrow: true }), a.link(proj, merged, { arrow: true }), a.link(local, merged, { arrow: true }), a.link(cli, merged, { arrow: true }), a.link(managed, merged, { arrow: true })]);
  a.pulse(merged); a.show(note); a.set(note, "lists combine: you cannot subtract", { color: "res" });
  a.say("A repository is not you. Until you trust the folder, its allow rules and risky modes are ignored.");
  a.dim([proj, local]); a.set(note, "tighter always; looser needs trust", { color: "ping" });
});
