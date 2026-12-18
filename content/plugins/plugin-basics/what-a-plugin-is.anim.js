anim("What a plugin is", (a) => {
  const root = a.box(130, 300, { label: "my-plugin/", sub: "one name, one version", color: "yellow", w: 260, h: 110, size: 24 });
  const man = a.box(560, 110, { label: ".claude-plugin/plugin.json", sub: "only file allowed here", color: "violet", w: 340, h: 80, size: 20 });
  const sk = a.box(560, 250, { label: "skills/review/SKILL.md", sub: "procedures", color: "green", w: 340, h: 80, size: 20 });
  const ag = a.box(560, 390, { label: "agents/ and hooks/", sub: "specialists and guards", color: "blue", w: 340, h: 80, size: 20 });
  const mcp = a.box(560, 530, { label: ".mcp.json", sub: "outside tools", color: "orange", w: 340, h: 80, size: 20 });
  const out = a.box(1010, 330, { label: "/my-plugin:review", sub: "namespaced", color: "teal", w: 300, h: 100, size: 22 });
  a.say("A plugin is a directory Claude Code installs, enables and removes as one unit.");
  a.show(root); a.pulse(root);
  a.say("The manifest gives it a name. It is the only file that belongs in .claude-plugin.");
  a.show(man); a.show(a.link(root, man, { arrow: true }));
  a.say("Everything else sits at the plugin root in default folders.");
  a.show([sk, ag, mcp]); a.show([a.link(root, sk, { arrow: true }), a.link(root, ag, { arrow: true }), a.link(root, mcp, { arrow: true })]);
  a.say("The plugin name prefixes what it provides, so two plugins can both have a review skill.");
  a.show(out); a.show(a.link(sk, out, { arrow: true })); a.pulse(out);
});
