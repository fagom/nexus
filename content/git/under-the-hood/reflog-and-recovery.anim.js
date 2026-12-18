anim("The reflog and recovery", (a) => {
  const c = [a.box(150, 200, { label: "one", color: "slate", w: 120, h: 60, size: 22 }), a.box(310, 200, { label: "two", color: "slate", w: 120, h: 60, size: 22 }), a.box(470, 200, { label: "three", color: "slate", w: 120, h: 60, size: 22 })];
  const br = a.box(470, 70, { label: "main", color: "orange", w: 120, h: 56, size: 22 });
  const rl = a.box(900, 200, { label: "reflog", sub: "HEAD@{0} reset · HEAD@{1} three", color: "violet", w: 330, h: 120 });
  const rec = a.box(900, 400, { label: "recovered", sub: "git reset --hard HEAD@{1}", color: "green", w: 330, h: 100 });
  const note = a.text(420, 450, "", { size: 26, mono: true, weight: 700 });
  a.say("You made three commits. `main` points at the newest.");
  a.show(c); a.show([a.link(c[1], c[0]), a.link(c[2], c[1])]); a.show(br); a.show(a.link(br, c[2], { dashed: true }));
  a.say("`git reset --hard HEAD~2` moves the label back. `git log` no longer shows two commits.");
  a.move(br, 150, 70); a.dim([c[1], c[2]]);
  a.say("But Git kept a **diary** of every move of HEAD. That is the reflog.");
  a.show(rl); a.pulse(rl);
  a.say("`HEAD@{1}` is where HEAD was one move ago. Reset to it and the work is back.");
  a.show(rec); a.show(a.link(rl, rec)); a.move(br, 470, 70); a.show([c[1], c[2]]);
  a.show(note); a.set(note, "committed work is rarely lost", { color: "res" });
  a.say("Limits: it is local, entries expire in weeks, and uncommitted edits were never recorded.");
  a.set(note, "local · temporary · committed only", { color: "err" });
});
