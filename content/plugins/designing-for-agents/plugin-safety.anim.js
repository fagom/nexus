anim("Safety and review", (a) => {
  const hooks = a.box(130, 130, { label: "hooks", sub: "run commands on events", color: "orange", w: 270, h: 90, size: 24 });
  const srv = a.box(130, 290, { label: "MCP servers", sub: "start processes", color: "violet", w: 270, h: 90, size: 22 });
  const bin = a.box(130, 450, { label: "bin/ and agents", sub: "shell path, tool lists", color: "green", w: 270, h: 90, size: 22 });
  const rev = a.box(580, 290, { label: "review", sub: "read what runs", color: "blue", w: 250, h: 100, size: 24 });
  const hosts = a.box(960, 160, { label: "hosts reached", sub: "vs network.hosts", color: "teal", w: 290, h: 100, size: 22 });
  const diff = a.box(960, 420, { label: "capability diff", sub: "new hook, host, tool", color: "rose", w: 290, h: 100, size: 22 });
  a.say("Three parts of a plugin execute code as the user: hooks, servers and executables.");
  a.show([hooks, srv, bin]);
  a.say("Review means reading what they run and which hosts they reach.");
  a.show(rev); a.show([a.link(hooks, rev, { arrow: true }), a.link(srv, rev, { arrow: true }), a.link(bin, rev, { arrow: true })]);
  a.show(hosts); a.show(a.link(rev, hosts, { arrow: true })); a.pulse(hosts);
  a.say("An update is a new decision. Diff what it can do, not how many lines changed.");
  a.show(diff); a.show(a.link(rev, diff, { arrow: true })); a.pulse(diff);
});
