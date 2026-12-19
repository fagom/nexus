anim("Ex commands and :global", (a) => {
  const cmd = a.box(640, 80, { label: ":g/TODO/m$", color: "orange", w: 340, h: 66, size: 28 });
  const src = a.cells(170, 220, ["TODO one", "keep", "TODO two", "keep too"], { color: "slate", w: 250, h: 56, gap: 10, size: 20 });
  const mark = a.text(640, 330, "", { size: 24, mono: true, weight: 700 });
  const out = a.cells(170, 420, ["", "", "", ""], { color: "slate", w: 250, h: 56, gap: 10, size: 20 });
  a.say("An **Ex command** acts on lines, not on the cursor. `:g/pattern/command` has two phases.");
  a.show(cmd); a.show(src); a.show(mark);
  a.say("Phase one **marks** every line that matches the pattern.");
  a.set(mark, "marking lines that match TODO", { color: "ping" });
  a.paint([src[0], src[2]], "orange"); a.pulse([src[0], src[2]]);
  a.say("Phase two runs the command on each marked line, in order. Here `m$` moves it to the end of the file.");
  a.show(out); a.set(mark, "running m$ on each marked line", { color: "res" });
  a.set(out[0], "keep"); a.set(out[1], "keep too"); a.set(out[2], "TODO one"); a.set(out[3], "TODO two");
  a.paint([out[0], out[1]], "slate"); a.paint([out[2], out[3]], "orange"); a.pulse([out[2], out[3]]);
  a.say("`:v/pattern/command` is the opposite: it runs on lines that do **not** match. That keeps order when you move the others.");
  a.set(mark, ":v/TODO/m0 puts the others on top", { color: "ping" });
  a.say("The whole `:g` is **one undo step**. Check the matches first with `:g/pattern/`, which just prints them.");
  a.pulse(cmd); a.paint(out, "green");
});
