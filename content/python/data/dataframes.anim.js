anim("DataFrames", (a) => {
  const head = a.grid(300, 130, [["item", "price", "qty"]], { w: 150, h: 54, color: "violet" });
  const rows = a.grid(300, 196, [["tea", "20", "3"], ["dosa", "60", "1"], ["idli", "40", "2"]], { w: 150, h: 54, color: "card" });
  const idx = a.cells(190, 196, ["0", "1", "2"], { vertical: true, w: 70, h: 54, gap: 6, color: "slate" });
  const col = a.box(960, 250, { label: "df['total']", sub: "price * qty", color: "green", w: 250, h: 100 });
  a.say("A **DataFrame** is a table: labelled columns, and an **index** that labels each row.");
  a.show(head.flat()); rows.flat().forEach((c) => a.show(c, { dur: 0.12 })); a.show(idx);
  a.say("Build one from a dict of columns or from a file, then **look first**: `head`, `info`, `describe`.");
  a.pulse(head.flat());
  a.say("A **Series** is one column. It keeps the index, so values stay aligned with their rows.");
  a.paint(rows.map((r) => r[1]), "blue"); a.pulse(rows.map((r) => r[1]));
  a.say("Derive a new column with one expression. It works on the whole column at once.");
  a.show(col); a.show(a.link(rows[1][2], col));
  a.paint(rows.map((r) => r[2]), "blue");
  a.say("No loop: operations are **vectorised** and aligned by index label.");
  a.pulse(col);
});
