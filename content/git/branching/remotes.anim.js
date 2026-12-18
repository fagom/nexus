anim("Remotes: fetch, pull and push", (a) => {
  const me = a.box(190, 250, { label: "your repo", sub: "main", shape: "db", color: "violet", w: 230, h: 140 });
  const org = a.box(640, 250, { label: "origin", sub: "shared copy", shape: "db", color: "slate", w: 230, h: 140 });
  const bob = a.box(1090, 250, { label: "teammate", sub: "main", shape: "db", color: "blue", w: 230, h: 140 });
  const track = a.box(190, 450, { label: "origin/main", sub: "last known remote", color: "orange", w: 240, h: 90 });
  const st = a.text(760, 450, "", { size: 28, mono: true, weight: 700 });
  a.say("A **remote** is another full copy of the repository. Git talks to it only when you ask.");
  a.show([me, org, bob]); a.show([a.link(me, org, { arrow: false }), a.link(bob, org, { arrow: false })]);
  a.say("`git push` uploads your new commits. It is refused if it would lose someone else's work.");
  a.send(me, org, { color: "res", label: "push" });
  a.say("A teammate pushes too. Now `origin` has a commit you do not.");
  a.send(bob, org, { color: "data", label: "push" }); a.pulse(org);
  a.say("`git fetch` downloads it and updates `origin/main`, your bookmark. **Your files do not change.**");
  a.show(track); a.send(org, track, { color: "ping", label: "fetch" }); a.show(st); a.set(st, "behind 1", { color: "err" });
  a.say("`git pull` is fetch plus a merge or rebase, so your own branch moves.");
  a.send(track, me, { color: "res", label: "merge" }); a.set(st, "up to date", { color: "res" }); a.pulse(me);
  a.say("If you also have local commits, you are **ahead and behind**. Integrate first, then push.");
  a.set(st, "ahead 1, behind 1", { color: "ping" });
});
