anim("Files and backends", (a) => {
  const ag = a.box(150, 240, { label: "agent", color: "violet", w: 170 });
  const tools = a.box(450, 240, { label: "file tools", sub: "read, write, edit, ls, grep", color: "blue", w: 290, h: 110 });
  const st = a.box(900, 130, { label: "state", sub: "this thread", color: "slate", w: 250, h: 80 });
  const store = a.box(900, 240, { label: "store", sub: "across threads", color: "orange", w: 250, h: 80 });
  const disk = a.box(900, 350, { label: "disk (confined)", sub: "root_dir", color: "teal", w: 250, h: 80 });
  const lock = a.box(450, 450, { label: "permissions", sub: "deny /secrets/**", color: "rose", w: 300, h: 100 });
  a.say("An agent keeps notes and bulky results in **files**, not in its prompt.");
  a.show([ag, tools]); a.show(a.link(ag, tools));
  a.say("The tools are always the same. The **backend** decides where bytes live.");
  a.show(st); a.show(a.link(tools, st)); a.pulse(st);
  a.say("A store keeps files across conversations. A composite backend routes `/memories/` there.");
  a.show(store); a.show(a.link(tools, store));
  a.say("A real folder is possible, confined to one root, with `..` refused.");
  a.show(disk); a.show(a.link(tools, disk));
  a.say("Permissions allow, deny or ask by path. The tools return a denial the model can read.");
  a.show(lock); a.pulse(lock);
});
