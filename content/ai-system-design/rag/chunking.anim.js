anim("Chunking documents", (a) => {
  const lines = ["Refunds are allowed", "within 14 days of", "delivery. Opened", "software is excluded."];
  const l = lines.map((s, i) => a.box(360, 130 + i * 86, { label: s, color: "slate", w: 420, h: 74 }));
  const cut = a.text(910, 260, "", { size: 30, mono: true, weight: 700 });
  const note = a.text(910, 340, "", { size: 28 });
  a.say("Long documents are split into **chunks**, because search returns chunks, not whole files.");
  a.show(l, { stagger: 0.2 }); a.show([cut, note]);
  a.say("Cut every so many characters and a sentence gets **split in half**.");
  a.paint(l.slice(0, 2), "blue"); a.paint(l.slice(2), "orange"); a.set(cut, "chunk 1 | chunk 2"); a.set(note, "rule and exception separated", { color: "err" });
  a.say("A search for refunds finds the first chunk, which says nothing about **software**.");
  a.pulse(l.slice(0, 2)); a.set(note, "answer is incomplete", { color: "err" });
  a.say("**Overlap**: repeat a little text between neighbours, so ideas on the border survive.");
  a.paint(l[1], "violet"); a.paint(l[2], "violet"); a.set(cut, "overlap: 2 lines"); a.set(note, "border text is in both", { color: "ping" });
  a.say("Better: split on **structure**, such as headings and paragraphs, and keep the heading with each chunk.");
  a.paint(l, "green"); a.set(cut, "§4 Refunds"); a.set(note, "one complete rule", { color: "res" });
  a.say("Small chunks match precisely but lack context; large ones bring noise. A few hundred tokens is a common start.");
  a.say("Test chunk sizes against **real questions**. This choice often matters more than the model.");
  a.pulse(cut);
});
