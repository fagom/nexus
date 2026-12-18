anim("How Git thinks", (a) => {
  const wf = a.box(190, 200, { label: "working folder", sub: "your files", color: "blue", w: 250, h: 110 });
  const ix = a.box(560, 200, { label: "staging area", sub: "next commit", color: "orange", w: 250, h: 110 });
  const repo = a.box(930, 200, { label: "repository", sub: "commits", shape: "db", color: "violet", w: 250, h: 130 });
  const c = [a.box(680, 440, { label: "c1", color: "slate", w: 100, h: 66 }), a.box(830, 440, { label: "c2", color: "slate", w: 100, h: 66 }), a.box(980, 440, { label: "c3", color: "green", w: 100, h: 66 })];
  const note = a.text(400, 440, "", { size: 26, mono: true, weight: 700 });
  a.say("Your files live in the **working folder**. Git does not record anything yet.");
  a.show(wf);
  a.say("`git add` copies a file's content into the **staging area**: a proposal for the next commit.");
  a.show(ix); a.show(a.link(wf, ix, { label: "git add" })); a.send(wf, ix, { color: "data" });
  a.say("`git commit` turns the staging area into a **snapshot** in the repository.");
  a.show(repo); a.show(a.link(ix, repo, { label: "git commit" })); a.send(ix, repo, { color: "res" });
  a.say("Each commit points to its **parent**, so history is a chain, newest at the end.");
  a.show(c); a.show([a.link(c[1], c[0]), a.link(c[2], c[1])]);
  a.say("A file that did not change is **not stored again**: the new snapshot points at the same content.");
  a.show(note); a.set(note, "same hash → stored once", { color: "res" }); a.pulse([c[1], c[2]]);
  a.say("The hash covers the content and the parent, so history cannot be changed quietly.");
  a.paint(c[2], "violet"); a.pulse(c[2]);
});
