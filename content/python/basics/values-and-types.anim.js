anim("Names, objects and mutability", (a) => {
  const a1 = a.box(150, 170, { label: "a", color: "blue", w: 110, h: 66 });
  const b1 = a.box(150, 300, { label: "b", color: "blue", w: 110, h: 66 });
  const obj = a.box(560, 235, { label: "[1, 2]", sub: "list, id 4410", color: "violet", w: 250, h: 110 });
  const n = a.box(560, 440, { label: "5", sub: "int, immutable", color: "slate", w: 250, h: 100 });
  const note = a.text(960, 235, "", { size: 28, mono: true, weight: 700 });
  a.say("A **name** is a label that points at an object. Assignment binds the label.");
  a.show([a1, obj]); a.show(a.link(a1, obj));
  a.say("`b = a` adds a second label on the **same** object. Nothing is copied.");
  a.show(b1); a.show(a.link(b1, obj)); a.show(note); a.set(note, "a is b → True", { color: "res" });
  a.say("A **list** can change in place, so `b.append(3)` changes what `a` sees too.");
  a.set(obj, "[1, 2, 3]"); a.pulse(obj); a.set(note, "a == [1, 2, 3]", { color: "err" });
  a.say("An `int`, `str` or `tuple` cannot change. `x += 1` makes a **new** object.");
  a.show(n); a.pulse(n);
  a.say("Use `.copy()` when you want two independent lists, and `is` only to compare with `None`.");
  a.paint(obj, "green");
});
