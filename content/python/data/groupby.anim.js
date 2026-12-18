anim("Group and aggregate", (a) => {
  const rows = a.cells(160, 140, ["N", "S", "N", "S", "N"], { color: "blue", w: 90 });
  const vals = a.cells(160, 220, ["10", "20", "30", "40", "50"], { color: "card", w: 90 });
  const gN = a.box(300, 400, { label: "group N", sub: "10, 30, 50", color: "teal", w: 220, h: 100 });
  const gS = a.box(600, 400, { label: "group S", sub: "20, 40", color: "orange", w: 220, h: 100 });
  const out = a.box(980, 400, { label: "sum: N 90, S 60", color: "green", w: 340 });
  a.say("`groupby` follows **split, apply, combine**.");
  a.show(rows); a.show(vals);
  a.say("**Split**: rows are sorted into groups by the key.");
  a.paint([rows[0], rows[2], rows[4]], "teal"); a.paint([rows[1], rows[3]], "orange");
  a.show([gN, gS]); a.send(vals[0], gN); a.send(vals[1], gS);
  a.say("**Apply**: a function runs on each group. Named aggregation labels the result columns.");
  a.pulse([gN, gS]);
  a.say("**Combine**: one row per group comes back.");
  a.show(out); a.show([a.link(gN, out), a.link(gS, out)]);
  a.say("`transform` returns a value for **every original row**, so you can attach each group's mean back.");
  a.pulse(vals);
});
