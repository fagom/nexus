anim("Reranking", (a) => {
  const q = a.box(130, 300, { label: "query", color: "blue", w: 160 });
  const s1 = a.box(430, 300, { label: "fast search", sub: "1M chunks", color: "green", w: 220 });
  const c = ["doc A", "doc B", "doc C", "doc D", "doc E"].map((s, i) => a.box(760, 130 + i * 86, { label: s, color: "slate", w: 180, h: 70 }));
  const rr = a.box(1090, 300, { label: "reranker", sub: "reads pairs", color: "violet", w: 220, h: 100 });
  const score = c.map((_, i) => a.text(900, 130 + i * 86, "", { size: 26, mono: true }));
  const note = a.text(430, 440, "", { size: 26 });
  a.say("Search over a million chunks must be fast, so it compares **precomputed vectors**. That is rough.");
  a.show([q, s1]); a.show(a.link(q, s1)); a.send(q, s1);
  a.say("So fetch **more than you need**, say 50 candidates. The right one is probably among them.");
  c.forEach((x) => { a.send(s1, x, { dur: 0.45 }); a.show(x, { dur: 0.15 }); }); a.show(note); a.set(note, "good recall, poor order");
  a.say("A **reranker** reads the query and one chunk **together**, which is far more accurate and far slower.");
  a.show(rr); c.forEach((x) => a.send(x, rr, { color: "data", dur: 0.45 }));
  a.say("It scores each pair. Only 50 of them, so the cost is bounded.");
  a.show(score, { stagger: 0.1 }); [0.31, 0.12, 0.44, 0.93, 0.58].forEach((v, i) => a.set(score[i], v.toFixed(2)));
  a.say("The list is reordered. **doc D**, fourth at first, was the best answer.");
  a.paint(c[3], "green");
  const order = [2, 4, 3, 0, 1]; // new row of each doc
  a.all(() => c.forEach((x, i) => { a.move(x, 760, 130 + order[i] * 86); a.move(score[i], 900, 130 + order[i] * 86); }));
  a.say("Pass only the top few to the model: less noise, lower cost, better answers.");
  a.set(note, "keep the top 3", { color: "res" });
});
