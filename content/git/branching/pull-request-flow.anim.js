anim("The pull request flow", (a) => {
  const br = a.box(160, 200, { label: "branch", sub: "add-idli", color: "blue", w: 200, h: 100 });
  const pr = a.box(470, 200, { label: "pull request", sub: "diff + checks", color: "orange", w: 240, h: 100 });
  const rev = a.box(790, 200, { label: "review", sub: "comments", color: "violet", w: 200, h: 100 });
  const main = a.box(1100, 200, { label: "main", shape: "db", color: "green", w: 200, h: 120 });
  const opt = [a.box(500, 440, { label: "merge commit", sub: "keeps every commit", color: "teal", w: 270, h: 90 }), a.box(810, 440, { label: "squash", sub: "one commit", color: "teal", w: 220, h: 90 }), a.box(1100, 440, { label: "rebase", sub: "linear, new hashes", color: "teal", w: 250, h: 90 })];
  a.say("A **pull request** is a platform feature: propose merging a pushed branch into `main`.");
  a.show([br, pr]); a.show(a.link(br, pr, { label: "push" })); a.send(br, pr, { color: "data" });
  a.say("Checks run automatically, and reviewers read the diff and comment.");
  a.show(rev); a.show(a.link(pr, rev)); a.send(pr, rev, { color: "ping" });
  a.say("To answer feedback, push **more commits to the same branch**. The pull request updates itself.");
  a.send(rev, br, { color: "err", label: "changes" }); a.send(br, pr, { color: "data", label: "fix" });
  a.say("If `main` moved on, merge `origin/main` into your branch and resolve conflicts early.");
  a.pulse(br);
  a.say("When it is approved and green, it lands on `main`.");
  a.show(main); a.show(a.link(rev, main, { color: "res" })); a.send(rev, main, { color: "res" });
  a.say("Three ways to land it leave three different histories. Pick one per team.");
  a.show(opt); a.pulse(opt);
});
