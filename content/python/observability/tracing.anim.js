anim("Tracing", (a) => {
  const root = a.box(250, 130, { label: "LangGraph", sub: "root span", color: "violet", w: 300, h: 70 });
  const m1 = a.box(420, 220, { label: "model → ChatModel", sub: "420 ms, 24 tokens", color: "orange", w: 420, h: 62 });
  const t = a.box(420, 295, { label: "tools → stock", sub: "2 ms", color: "teal", w: 420, h: 62 });
  const m2 = a.box(420, 370, { label: "model → ChatModel", sub: "380 ms, 31 tokens", color: "orange", w: 420, h: 62 });
  const mine = a.box(420, 450, { label: "retrieve (your span)", sub: "query, hits=2", color: "green", w: 420, h: 62 });
  const be = a.box(1000, 280, { label: "backend", sub: "OTLP", shape: "db", color: "slate", w: 200, h: 130 });
  a.say("A **span** is one unit of work: name, start, end, attributes and a parent.");
  a.show(root);
  a.say("Spans nest. One request becomes a **trace**, a tree of spans.");
  a.show([m1, t, m2]); a.show([a.link(root, m1), a.link(root, t), a.link(root, m2)]);
  a.say("Instrument LangChain **once**, and every model, tool and node is recorded for you.");
  a.pulse([m1, t, m2]);
  a.say("Add your own spans for retrieval and business steps, with attributes you will search by.");
  a.show(mine); a.show(a.link(root, mine));
  a.say("Spans are batched in the background and sent to a backend. Tracing must never break a request.");
  a.show(be); a.send(root, be, { color: "data" });
});
