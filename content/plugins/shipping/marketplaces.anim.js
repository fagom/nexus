anim("Marketplaces", (a) => {
  const mk = a.box(130, 250, { label: "marketplace.json", sub: "name, owner, plugins", color: "blue", w: 300, h: 110, size: 22 });
  const e1 = a.box(560, 110, { label: "./plugins/demo-tools", sub: "relative source", color: "green", w: 300, h: 80, size: 20 });
  const e2 = a.box(560, 250, { label: "github: acme/lint-kit", sub: "own repository", color: "violet", w: 300, h: 80, size: 20 });
  const e3 = a.box(560, 390, { label: "git-subdir: monorepo", sub: "folder in a repo", color: "orange", w: 300, h: 80, size: 20 });
  const inst = a.box(1000, 250, { label: "install demo-tools@team-market", sub: "entry name = install id", color: "teal", w: 340, h: 110, size: 20 });
  a.say("A marketplace is one file listing plugins and where each comes from.");
  a.show(mk); a.pulse(mk);
  a.say("Each entry has a source: a relative path, a repository, a subdirectory, an archive or a package.");
  a.show([e1, e2, e3]); a.show([a.link(mk, e1, { arrow: true }), a.link(mk, e2, { arrow: true }), a.link(mk, e3, { arrow: true })]);
  a.say("Users install by the entry name. Keep it the same as the manifest name.");
  a.show(inst); a.show(a.link(e1, inst, { arrow: true })); a.pulse(inst);
});
