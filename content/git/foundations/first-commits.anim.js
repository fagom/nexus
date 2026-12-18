anim("Your first commits", (a) => {
  const you = a.box(150, 200, { label: "you", sub: "edit files", color: "blue", w: 190, h: 100 });
  const files = a.box(450, 200, { label: "working folder", color: "slate", w: 230, h: 100 });
  const idx = a.box(760, 200, { label: "index", sub: "git add", color: "orange", w: 200, h: 100 });
  const hist = a.box(1060, 200, { label: "history", sub: "git commit", shape: "db", color: "violet", w: 200, h: 130 });
  const st = a.text(640, 430, "", { size: 28, mono: true, weight: 700 });
  a.say("`git init` turns a folder into a repository. History lives in the hidden `.git` folder.");
  a.show([you, files]); a.show(a.link(you, files));
  a.say("The loop: **edit**, check with `git status`, **stage** with `git add`, **commit** with a message.");
  a.show([idx, hist]); a.show([a.link(files, idx), a.link(idx, hist)]);
  a.show(st); a.set(st, "?? menu.txt   (untracked)", { color: "err" });
  a.send(files, idx, { color: "data" }); a.set(st, "A  menu.txt   (staged)", { color: "ping" });
  a.send(idx, hist, { color: "res" }); a.set(st, "clean: nothing to commit", { color: "res" });
  a.say("`git diff` shows what you have **not** staged. `git diff --cached` shows what a commit would record.");
  a.pulse([files, idx]);
  a.say("`git log` reads history back. A good message is a short imperative subject, and a body that says why.");
  a.pulse(hist);
});
