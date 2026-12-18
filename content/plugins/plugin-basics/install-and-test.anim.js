anim("Installing and testing", (a) => {
  const mk = a.box(130, 250, { label: "marketplace", sub: "catalogue of plugins", color: "blue", w: 270, h: 100, size: 24 });
  const inst = a.box(560, 250, { label: "install name@marketplace", sub: "fetch and enable", color: "green", w: 320, h: 100, size: 22 });
  const u = a.box(1000, 110, { label: "user", sub: "every project", color: "slate", w: 240, h: 80 });
  const p = a.box(1000, 260, { label: "project", sub: "committed, shared", color: "violet", w: 240, h: 80 });
  const l = a.box(1000, 410, { label: "local", sub: "just you, wins", color: "orange", w: 240, h: 80 });
  const dev = a.box(560, 520, { label: "--plugin-dir + /reload-plugins", sub: "test without publishing", color: "teal", w: 360, h: 90, size: 20 });
  a.say("Users add a marketplace, then install a plugin from it as name@marketplace.");
  a.show([mk, inst]); a.show(a.link(mk, inst, { arrow: true })); a.pulse(inst);
  a.say("The install is recorded at a scope. User, project and local settings each list plugins.");
  a.show([u, p, l]); a.show([a.link(inst, u, { arrow: true }), a.link(inst, p, { arrow: true }), a.link(inst, l, { arrow: true })]);
  a.say("The most specific layer wins: local over project over user.");
  a.pulse(l);
  a.say("While developing, load the directory directly and reload in place instead of publishing.");
  a.show(dev); a.pulse(dev);
});
