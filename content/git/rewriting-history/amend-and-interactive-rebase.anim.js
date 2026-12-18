anim("Amend and interactive rebase", (a) => {
  const c = [a.box(150, 150, { label: "wip", color: "slate", w: 150, h: 58, size: 22 }), a.box(150, 225, { label: "fix typo", color: "slate", w: 150, h: 58, size: 22 }), a.box(150, 300, { label: "add dosa", color: "slate", w: 150, h: 58, size: 22 }), a.box(150, 375, { label: "debug print", color: "rose", w: 150, h: 58, size: 22 })];
  const reb = a.box(540, 250, { label: "git rebase -i", sub: "pick · fixup · drop", color: "violet", w: 270, h: 110 });
  const out = [a.box(930, 190, { label: "add dosa", color: "green", w: 190, h: 60, size: 22 }), a.box(930, 270, { label: "wip", color: "green", w: 190, h: 60, size: 22 })];
  const note = a.text(640, 520, "", { size: 26, mono: true, weight: 700 });
  a.say("Before you share work, make it read like a clean story. Start with the messy series.");
  a.show(c);
  a.say("`git commit --amend` replaces only the **last** commit: add a forgotten file, or fix the message.");
  a.pulse(c[3]);
  a.say("`git rebase -i` lists your commits oldest first and lets you `pick`, `reword`, `squash`, `fixup` or `drop` each.");
  a.show(reb); a.show(a.link([240, 250], reb, { arrow: true })); a.pulse(reb);
  a.say("Reorder lines to reorder commits. Fold the typo fix into its commit with `fixup`, and `drop` the debug print.");
  a.paint(c[1], "orange"); a.paint(c[3], "rose"); a.dim([c[3]]);
  a.say("Each replayed commit is **new**, with a new hash. The old ones stay in the reflog.");
  a.show(out); a.show([a.link(reb, out[0]), a.link(reb, out[1])]);
  a.show(note); a.set(note, "new hashes", { color: "res" });
  a.say("Rewrite only commits nobody else has. Pushed history is a promise.");
  a.set(note, "shared? do not rewrite", { color: "err" }); a.pulse(out);
});
