anim("CLAUDE.md and memory", (a) => {
  const user = a.box(150, 150, { label: "~/.claude/CLAUDE.md", sub: "you, everywhere", color: "blue", w: 290, h: 80, size: 22 });
  const proj = a.box(480, 150, { label: "./CLAUDE.md", sub: "the team", color: "green", w: 220, h: 80 });
  const local = a.box(780, 150, { label: "CLAUDE.local.md", sub: "you, here", color: "orange", w: 260, h: 80, size: 22 });
  const ctx = a.box(640, 340, { label: "context", sub: "concatenated, nearest last", color: "violet", w: 340, h: 100 });
  const imp = a.box(240, 340, { label: "@docs/style.md", sub: "import, 4 hops max", color: "teal", w: 270, h: 90, size: 22 });
  const rule = a.box(1060, 340, { label: ".claude/rules", sub: "paths: src/api/**", color: "yellow", w: 270, h: 90 });
  const mem = a.box(640, 500, { label: "auto memory", sub: "notes Claude keeps", color: "slate", w: 300, h: 80 });
  a.say("Every session starts blank. `CLAUDE.md` files are loaded at the start of each one.");
  a.show([user, proj, local]);
  a.say("They are all **concatenated**, broadest first, so the file nearest you is read last.");
  a.show(ctx); a.show([a.link(user, ctx, { arrow: true }), a.link(proj, ctx, { arrow: true }), a.link(local, ctx, { arrow: true })]); a.pulse(ctx);
  a.say("`@path` imports pull in other files, up to four hops deep, and not inside code blocks.");
  a.show(imp); a.show(a.link(imp, ctx, { arrow: true }));
  a.say("Rules with `paths` load only when you work on matching files.");
  a.show(rule); a.show(a.link(rule, ctx, { arrow: true, dashed: true }));
  a.say("Auto memory is different: notes Claude writes for itself, stored outside the repository.");
  a.show(mem); a.show(a.link(mem, ctx, { arrow: true, dashed: true })); a.pulse(mem);
});
