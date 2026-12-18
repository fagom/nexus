anim("Your first plugin", (a) => {
  const proj = a.box(130, 250, { label: ".claude/", sub: "skills, agents, settings", color: "slate", w: 260, h: 110, size: 24 });
  const move = a.box(560, 150, { label: "move files", sub: "skills/ agents/ commands/", color: "green", w: 300, h: 90, size: 22 });
  const hooks = a.box(560, 330, { label: "hooks/hooks.json", sub: "wrap in a hooks key", color: "orange", w: 300, h: 90, size: 22 });
  const vars = a.box(560, 510, { label: "${CLAUDE_PLUGIN_ROOT}", sub: "not the project dir", color: "violet", w: 300, h: 90, size: 20 });
  const val = a.box(1000, 330, { label: "claude plugin validate", sub: "errors fail, warnings inform", color: "teal", w: 320, h: 110, size: 22 });
  a.say("Start from a working .claude folder. Skills, commands and agents keep their format.");
  a.show(proj); a.show(move); a.show(a.link(proj, move, { arrow: true }));
  a.say("Hooks move into hooks/hooks.json, and the events go inside a top-level hooks key.");
  a.show(hooks); a.show(a.link(proj, hooks, { arrow: true })); a.pulse(hooks);
  a.say("Scripts are reached through the plugin root variable because the install path is not yours.");
  a.show(vars); a.show(a.link(hooks, vars, { arrow: true }));
  a.say("Validate before you share. Errors stop loading, warnings are worth reading.");
  a.show(val); a.show([a.link(move, val, { arrow: true }), a.link(vars, val, { arrow: true })]); a.pulse(val);
});
