anim("Joins and reshaping", (a) => {
  const L = a.cells(150, 150, ["A", "B", "C"], { color: "blue", vertical: true, w: 110, h: 54, gap: 6 });
  const R = a.cells(420, 150, ["B", "C", "D"], { color: "orange", vertical: true, w: 110, h: 54, gap: 6 });
  const inner = a.box(780, 150, { label: "inner: B, C", color: "green", w: 260 });
  const left = a.box(780, 240, { label: "left: A, B, C", color: "teal", w: 260 });
  const wide = a.box(780, 400, { label: "wide: one row per id", color: "violet", w: 300 });
  const long = a.box(1100, 400, { label: "long", color: "slate", w: 150 });
  a.say("A **join** matches rows from two tables on a key.");
  a.show(L); a.show(R);
  a.say("**inner** keeps keys in both. A key missing on one side is dropped.");
  a.paint([L[1], L[2], R[0], R[1]], "green"); a.show(inner);
  a.say("**left** keeps every left row and fills gaps with NaN. Check for duplicate keys first, or rows multiply.");
  a.show(left); a.paint(L[0], "teal");
  a.say("`concat` stacks tables on top of each other, or side by side.");
  a.pulse([L[0], R[2]]);
  a.say("`melt` goes wide to long, and `pivot` goes back.");
  a.show([wide, long]); a.show(a.link(wide, long)); a.pulse(wide);
});
