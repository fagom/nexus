anim("A replicated log", (a) => {
  const prod = a.box(120, 130, { label: "producer", color: "blue", w: 170 });
  const rows = ["leader", "follower 1", "follower 2"].map((n, i) => ({
    name: a.text(250, 260 + i * 110, n, { size: 26, color: "muted", anchor: "start" }),
    cells: a.cells(470, 260 + i * 110, ["a", "b", "c", "d", "e"], { w: 80, h: 70, gap: 10 }),
  }));
  const hw = a.text(680, 180, "", { size: 26, mono: true, color: "res" });
  a.say("A log is an **append-only** sequence. Replicate it and it survives losing machines.");
  a.show(rows.map((r) => r.name)); a.show(prod); a.show(hw);
  a.say("The producer writes to the **leader**, which appends at the next offset.");
  const append = (i) => { a.send(prod, rows[0].cells[i], { label: "abcde"[i], dur: 0.6 }); a.show(rows[0].cells[i], { dur: 0.15 }); };
  const copy = (f, i) => { a.send(rows[0].cells[i], rows[f].cells[i], { color: "data", dur: 0.5 }); a.show(rows[f].cells[i], { dur: 0.15 }); };
  append(0); append(1); append(2);
  a.say("Followers **pull** new entries and append them in the same order.");
  [0, 1, 2].forEach((i) => a.all(() => { a.send(rows[0].cells[i], rows[1].cells[i], { color: "data", dur: 0.5 }); a.send(rows[0].cells[i], rows[2].cells[i], { color: "data", dur: 0.5 }); }));
  a.all(() => [1, 2].forEach((f) => a.show([rows[f].cells[0], rows[f].cells[1], rows[f].cells[2]])));
  a.say("An entry is **committed** once enough replicas have it. Readers only see committed entries.");
  a.set(hw, "committed up to: c"); a.paint([rows[0].cells.slice(0, 3), rows[1].cells.slice(0, 3), rows[2].cells.slice(0, 3)].flat(), "green");
  a.say("Two more are appended, but only follower 1 copies them in time. Then the leader **dies**.");
  append(3); append(4); copy(1, 3);
  a.all(() => { a.dim(rows[0].cells); a.dim(rows[0].name); });
  a.say("Follower 1 has every committed entry, so it becomes leader. Entry **e** was never committed and is gone.");
  a.set(rows[1].name, "new leader", { color: "res" }); copy(2, 3);
  a.paint([rows[1].cells[3], rows[2].cells[3]], "green"); a.set(hw, "committed up to: d");
  a.say("A producer that waited for the acknowledgement knows to **send e again**.");
  a.send(prod, rows[1].cells[4], { color: "ping", label: "e again" }); a.show(rows[1].cells[4]);
});
