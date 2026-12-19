anim("Navigation and Git", (a) => {
  const you = a.box(110, 120, { label: "mai", sub: "typed query", color: "blue", w: 170, h: 76 });
  const list = a.cells(520, 80, ["src/main.lua", "src/mail.py", "README.md", "docs/make.md"], { color: "slate", w: 250, h: 44, gap: 8, size: 19, vertical: true });
  const note = a.text(640, 330, "", { size: 24, mono: true });
  const rows = a.cells(250, 410, ["one", "TWO", "three", "four", "five"], { color: "slate", w: 150, h: 46, gap: 8, size: 22 });
  const signs = a.cells(250, 480, ["", "+", "", "", "+"], { color: "green", w: 150, h: 40, gap: 8, size: 26 });
  const diff = a.box(1060, 440, { label: "git diff -U0", sub: "@@ -2 +2 @@   @@ -4,0 +5 @@", color: "orange", w: 300, h: 90 });
  a.say("A picker narrows a list as you type: your letters must appear in the item in order, not next to each other.");
  a.show(you); a.show(list); a.show(note); a.set(note, "vim.fn.matchfuzzy(items, 'mai')", { color: "res" });
  a.dim(list[2]); a.dim(list[3]); a.paint(list[0], "green"); a.paint(list[1], "green"); a.pulse([list[0], list[1]]);
  a.say("Diff mode shows differences between buffers: `]c` jumps to a change, `do` pulls it in, `dp` pushes it out.");
  a.set(note, "]c   do   dp   :diffthis", { color: "ping" });
  a.say("Git prints hunk headers. `-U0` removes the context, so each header gives exactly the changed lines.");
  a.show(rows); a.show(diff); a.set(note, "@@ -a,b +c,d @@  ->  lines c .. c+d-1", { color: "res" });
  a.paint(rows[1], "orange"); a.paint(rows[4], "orange"); a.pulse([rows[1], rows[4]]);
  a.say("An **extmark** with `sign_text` draws a sign in the sign column. Clear the namespace first, so a rerun does not duplicate.");
  a.show(signs); a.pulse([signs[1], signs[4]]); a.set(note, "nvim_buf_set_extmark(0, ns, row, 0, { sign_text = '+' })", { color: "res" });
});
