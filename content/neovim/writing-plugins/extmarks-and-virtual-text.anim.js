anim("Extmarks and virtual text", (a) => {
  const rows = a.cells(250, 110, ["alpha beta TODO one", "second line", "third TODO two"], { color: "slate", w: 330, h: 50, gap: 8, size: 20, vertical: true });
  const mark = a.box(900, 110, { label: "extmark", sub: "ns, row, col, opts", color: "violet", w: 240, h: 76 });
  const note = a.text(640, 340, "", { size: 24, mono: true });
  const virt = a.cells(250, 410, [" <- 19 chars", "  >> sign", "virtual line"], { color: "orange", w: 230, h: 46, gap: 10, size: 19 });
  const ns = a.cells(250, 500, ["namespace: hints", "namespace: demo"], { color: "teal", w: 240, h: 46, gap: 12, size: 20 });
  a.say("An **extmark** is a position the editor keeps correct as text changes. It lives in a namespace you own.");
  a.show(rows); a.show(mark); a.show(note); a.show(a.link(mark, rows[0])); a.set(note, "nvim_buf_set_extmark(0, ns, 0, 11, { end_col = 15, hl_group = 'Search' })", { color: "res" });
  a.paint(rows[0], "orange"); a.pulse(rows[0]);
  a.say("Insert a line above and the mark moves with its text. Nothing needs recomputing.");
  a.set(note, "after inserting a line above: row 0 becomes row 1", { color: "ping" }); a.pulse(mark);
  a.say("Virtual text, signs and virtual lines are drawn by the editor, and the buffer text is unchanged.");
  a.show(virt); a.pulse(virt); a.set(note, "virt_text, sign_text, virt_lines", { color: "res" });
  a.say("Namespaces keep plugins apart: clearing one leaves the others alone.");
  a.show(ns); a.dim(ns[0]); a.set(note, "nvim_buf_clear_namespace(0, hints, 0, -1)", { color: "res" }); a.pulse(ns[1]);
  a.say("Every decoration plugin loops: trigger, **clear**, compute, draw. Clearing first makes it safe to run again.");
  a.set(note, "clear -> compute -> draw", { color: "ping" }); a.pulse(mark);
});
