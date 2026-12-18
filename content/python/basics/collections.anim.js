anim("Lists, dicts, sets and tuples", (a) => {
  const L = a.cells(150, 140, ["a", "b", "c", "d"], { color: "blue", index: true });
  const D = [a.box(190, 330, { label: "'tea' → 20", color: "green", w: 250, h: 60, size: 22 }), a.box(190, 400, { label: "'dosa' → 60", color: "green", w: 250, h: 60, size: 22 })];
  const S = a.cells(700, 330, ["1", "2", "3"], { color: "orange" });
  const T = a.cells(700, 140, ["x", "y"], { color: "slate" });
  const n = a.text(1000, 250, "", { size: 28, mono: true, weight: 700 });
  a.say("A **list** is ordered and indexed. Reading `items[2]` jumps straight there.");
  a.show(L); a.pulse(L[2]); a.show(n); a.set(n, "append: fast, insert at front: slow", { color: "muted" });
  a.say("A **dict** finds a value by its **key**, in about constant time, however large it grows.");
  a.show(D); a.pulse(D[0]);
  a.say("A **set** keeps unique items only, and answers `in` quickly.");
  a.show(S); a.paint(S[1], "green"); a.pulse(S[1]);
  a.say("A **tuple** is fixed once made, so it is safe to use as a dict key.");
  a.show(T); a.paint(T, "violet");
  a.say("Pick by the question you ask most: by position, by key, by membership, or fixed.");
});
