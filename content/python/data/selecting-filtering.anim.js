anim("Selecting and filtering", (a) => {
  const g = a.grid(230, 140, [["tea", "20", "N"], ["dosa", "60", "S"], ["idli", "40", "N"]], { w: 140, h: 56, color: "card" });
  const head = a.grid(230, 78, [["item", "price", "zone"]], { w: 140, h: 44, color: "violet" });
  const mask = a.cells(720, 140, ["F", "T", "T"], { vertical: true, w: 80, h: 56, gap: 6, color: "slate" });
  const out = a.box(1000, 200, { label: "price > 30", sub: "dosa, idli", color: "green", w: 250, h: 100 });
  a.say("Select **columns** by name: `df['price']` is one column, `df[['item','price']]` is a smaller table.");
  a.show(head.flat()); g.flat().forEach((c) => a.show(c, { dur: 0.1 }));
  a.paint(g.map((r) => r[1]), "blue"); a.pulse(g.map((r) => r[1]));
  a.say("`loc` selects by **label**, `iloc` by **position**. Know which one you mean.");
  a.paint(g.map((r) => r[1]), "card"); a.paint(g[1], "teal"); a.pulse(g[1]);
  a.say("A **boolean mask** keeps rows where a condition holds. Combine tests with `&` and `|`, in brackets.");
  a.paint(g[1], "card"); a.show(mask); a.paint([mask[1], mask[2]], "green");
  a.show(out); a.show(a.link(mask[1], out));
  a.say("Assign with `loc` in **one step**. Chained `df[a][b] = x` may change a copy and silently do nothing.");
  a.paint(out, "orange"); a.pulse(out);
});
