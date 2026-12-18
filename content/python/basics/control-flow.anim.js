anim("Control flow", (a) => {
  const test = a.box(300, 170, { label: "score >= 40 ?", color: "violet", w: 280 });
  const yes = a.box(150, 340, { label: "pass", color: "green", w: 170 });
  const no = a.box(450, 340, { label: "fail", color: "rose", w: 170 });
  const items = a.cells(780, 170, ["tea", "dosa", "idli"], { color: "blue", w: 110 });
  const ptr = a.dot(780, 255, { color: "ping", label: "item" });
  const m = a.box(900, 400, { label: "match: (x, y)", sub: "unpack by shape", color: "teal", w: 340, h: 100 });
  a.say("`if` / `elif` / `else` pick **one** branch. Only the first true test runs.");
  a.show([test, yes, no]); a.show([a.link(test, yes), a.link(test, no)]);
  a.send(test, yes, { color: "res" }); a.paint(yes, "green"); a.pulse(yes);
  a.say("A `for` loop walks the **collection itself**, not an index you manage.");
  a.show(items); a.show(ptr);
  a.move(ptr, 835, 255); a.move(ptr, 945, 255); a.move(ptr, 1055, 255);
  a.say("`enumerate` gives the position too, and `zip` walks two lists in step.");
  a.pulse(items);
  a.say("`while` repeats until a condition changes, so make sure something changes.");
  a.say("`match` takes a value apart by its **shape**, with a default case last.");
  a.show(m); a.pulse(m);
});
