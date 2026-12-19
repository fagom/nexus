anim("Visual block and increments", (a) => {
  const rows = a.grid(250, 130, [["short", "", ""], ["longer line", "", ""], ["mid", "", ""]], { w: 210, h: 54, gap: 8, color: "slate", size: 20 });
  const blk = a.zone(250, 130, 230, 190, "block", { color: "orange" });
  const key = a.text(640, 380, "", { size: 30, mono: true, weight: 700 });
  const note = a.text(640, 440, "", { size: 22, mono: true });
  const nums = a.cells(260, 540, ["0", "0", "0", "0"], { color: "blue", w: 100, h: 56, gap: 14, size: 26 });
  a.say("`Ctrl-v` selects a **rectangle**. Move with `jj` and the block covers the same columns on three lines.");
  a.show(rows); a.show(blk); a.show(key); a.show(note);
  a.set(key, "Ctrl-v  j  j", { color: "res" }); a.paint(rows.map((r) => r[0]), "orange");
  a.say("`I` types before the block on every line. You type once, and `Esc` copies it to the other lines.");
  a.set(key, "I# <Esc>", { color: "res" }); a.set(note, "inserted on all three lines", { color: "ping" });
  a.set(rows[0][0], "# short"); a.set(rows[1][0], "# longer line"); a.set(rows[2][0], "# mid"); a.pulse(rows.map((r) => r[0]));
  a.say("`$` before `A` makes the block reach each line's end, so ragged lines all get the text at their own end.");
  a.set(key, "Ctrl-v  jj  $  A;", { color: "res" }); a.set(note, "append at every line end", { color: "ping" });
  a.set(rows[0][1], ";"); a.set(rows[1][1], ";"); a.set(rows[2][1], ";"); a.paint(rows.map((r) => r[1]), "green");
  a.say("`Ctrl-a` adds one to a number. In Visual mode `g Ctrl-a` adds 1, 2, 3 ... so a column of zeros becomes a sequence.");
  a.show(nums); a.set(key, "VG  g Ctrl-a", { color: "res" }); a.set(note, "number a column", { color: "ping" });
  a.set(nums[0], "1"); a.set(nums[1], "2"); a.set(nums[2], "3"); a.set(nums[3], "4"); a.paint(nums, "green"); a.pulse(nums);
});
