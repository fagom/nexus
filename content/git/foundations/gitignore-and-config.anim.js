anim("Ignoring files and configuring Git", (a) => {
  const files = [a.box(170, 130, { label: "main.py", color: "green", w: 190, h: 56, size: 22 }), a.box(170, 200, { label: "app.log", color: "rose", w: 190, h: 56, size: 22 }), a.box(170, 270, { label: "build/", color: "rose", w: 190, h: 56, size: 22 }), a.box(170, 340, { label: "important.log", color: "green", w: 190, h: 56, size: 22 })];
  const gi = a.box(520, 235, { label: ".gitignore", sub: "*.log  !important.log  build/", color: "orange", w: 330, h: 110, size: 22 });
  const repo = a.box(900, 235, { label: "repository", shape: "db", color: "violet", w: 220, h: 130 });
  const cfg = a.box(520, 470, { label: "git config", sub: "system → global → local", color: "teal", w: 340, h: 100 });
  const trk = a.box(1000, 470, { label: "already tracked?", sub: "git rm --cached", color: "rose", w: 280, h: 100 });
  a.say("Some files should never be committed: output, logs, secrets. A **`.gitignore`** lists patterns to skip.");
  a.show(files); a.show(gi);
  a.say("Last match wins, and `!` makes an **exception**. `important.log` stays visible.");
  a.send(files[0], gi); a.show(repo); a.show(a.link(gi, repo));
  a.send(files[0], repo, { color: "res" }); a.send(files[3], repo, { color: "res" }); a.dim([files[1], files[2]]);
  a.say("**Configuration** has three scopes. The closest one wins: local beats global beats system.");
  a.show(cfg); a.pulse(cfg);
  a.say("Ignore rules do **not** apply to files Git already tracks. Stop tracking one with `git rm --cached`.");
  a.show(trk); a.pulse(trk);
  a.say("Treat a pushed secret as public. Revoke it first, then clean up history.");
  a.paint(trk, "violet");
});
