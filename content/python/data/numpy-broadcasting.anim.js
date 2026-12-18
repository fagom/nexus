anim("Broadcasting", (a) => {
  const A = a.grid(170, 140, [["1", "2", "3"], ["4", "5", "6"]], { w: 80, h: 56, color: "blue" });
  const B = a.cells(520, 140, ["10", "20", "30"], { w: 80, h: 56, color: "orange" });
  const stretch = a.grid(520, 230, [["10", "20", "30"]], { w: 80, h: 56, color: "slate" });
  const out = a.grid(860, 140, [["11", "22", "33"], ["14", "25", "36"]], { w: 90, h: 56, color: "green" });
  const rule = a.text(640, 480, "", { size: 28, mono: true, weight: 700 });
  a.say("**Broadcasting** lets arrays of different shapes work together without copying.");
  a.show(A.flat()); a.show(B); a.show(rule); a.set(rule, "(2, 3) + (3,)", { color: "muted" });
  a.say("Rule: line the shapes up from the **right**. Each pair must be equal, or one must be 1.");
  a.set(rule, "3 vs 3 ok;  2 vs (missing) ok", { color: "res" });
  a.say("The small array is **stretched** along the missing axis, virtually, with no copy.");
  a.show(stretch.flat()); a.pulse(stretch.flat());
  a.say("The result has the larger shape.");
  out.flat().forEach((c) => a.show(c, { dur: 0.12 }));
  a.say("Shapes (2, 3) and (2,) do **not** line up: that raises an error. Add an axis with `[:, None]`.");
  a.set(rule, "(2,3)+(2,) → error", { color: "err" });
  a.say("`A @ B` is matrix multiplication. Normalise rows first, and it is cosine similarity in one line.");
});
