anim("Planning with todos", (a) => {
  const t = [a.box(300, 150, { label: "gather", color: "slate", w: 300, h: 64 }), a.box(300, 230, { label: "analyse", color: "slate", w: 300, h: 64 }), a.box(300, 310, { label: "report", color: "slate", w: 300, h: 64 })];
  const st = [a.text(520, 150, "", { size: 24, mono: true }), a.text(520, 230, "", { size: 24, mono: true }), a.text(520, 310, "", { size: 24, mono: true })];
  const tool = a.box(880, 230, { label: "write_todos", sub: "replaces the whole list", color: "violet", w: 300, h: 110 });
  const chk = a.box(640, 450, { label: "all completed?", color: "orange", w: 280 });
  a.say("The agent writes its **plan** as a list, so nothing falls between deciding and doing.");
  a.show(t); a.show(tool);
  a.say("Each item is `pending`, `in_progress` or `completed`.");
  a.show(st); a.set(st[0], "in_progress"); a.set(st[1], "pending"); a.set(st[2], "pending"); a.paint(t[0], "blue");
  a.say("Progress is one call to `write_todos` with the full list. The new list replaces the old.");
  a.pulse(tool); a.set(st[0], "completed"); a.set(st[1], "completed"); a.set(st[2], "in_progress");
  a.paint([t[0], t[1]], "green"); a.paint(t[2], "blue");
  a.say("The agent says 'Draft ready.' But the list says `report` is **still in progress**.");
  a.show(chk); a.pulse(t[2]);
  a.say("Trust the **state**, not the claim. Code can refuse the answer while items are open.");
  a.paint(chk, "rose"); a.set(chk, "unfinished: report");
});
