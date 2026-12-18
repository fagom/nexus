anim("Servers, executables and options", (a) => {
  const mcp = a.box(130, 150, { label: ".mcp.json", sub: "servers the plugin starts", color: "orange", w: 270, h: 100, size: 22 });
  const bin = a.box(130, 350, { label: "bin/", sub: "on the Bash path", color: "green", w: 270, h: 100, size: 24 });
  const sub = a.box(560, 250, { label: "substitute variables", sub: "ROOT, PROJECT, user_config", color: "violet", w: 320, h: 110, size: 22 });
  const cfg = a.box(560, 470, { label: "userConfig", sub: "typed options", color: "blue", w: 280, h: 100, size: 22 });
  const store = a.box(1000, 470, { label: "credential store", sub: "sensitive: true", color: "rose", w: 280, h: 100, size: 22 });
  const run = a.box(1000, 250, { label: "server starts", sub: "tools in context", color: "teal", w: 270, h: 100, size: 22 });
  a.say("A plugin declares servers in .mcp.json and can put executables in bin/.");
  a.show([mcp, bin]);
  a.say("Paths use the plugin root variable, so they work wherever the plugin is installed.");
  a.show(sub); a.show([a.link(mcp, sub, { arrow: true }), a.link(bin, sub, { arrow: true })]); a.pulse(sub);
  a.show(run); a.show(a.link(sub, run, { arrow: true }));
  a.say("Options are asked for at enable time. Secrets go to the credential store, not a settings file.");
  a.show([cfg, store]); a.show([a.link(cfg, sub, { arrow: true }), a.link(cfg, store, { arrow: true, dashed: true })]); a.pulse(store);
});
