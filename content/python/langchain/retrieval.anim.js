anim("Retrieval-augmented generation", (a) => {
  const docs = a.box(130, 170, { label: "documents", shape: "db", color: "slate", w: 160, h: 110 });
  const chunks = a.cells(350, 170, ["c1", "c2", "c3"], { color: "blue", w: 80 });
  const store = a.box(700, 170, { label: "vector store", sub: "vector + text + source", color: "violet", w: 280, h: 110 });
  const q = a.box(130, 400, { label: "question", color: "orange", w: 180 });
  const top = a.box(700, 400, { label: "nearest chunks", sub: "k = 2, above floor", color: "teal", w: 280, h: 100 });
  const ans = a.box(1050, 290, { label: "answer + sources", color: "green", w: 260, h: 100 });
  a.say("**Index**: cut documents into chunks, embed each, store the vector with its text and source.");
  a.show(docs); a.show(chunks); a.show(store); a.send(docs, chunks[0]); a.send(chunks[2], store);
  a.say("A question is embedded the **same way** and compared with the stored vectors.");
  a.show(q); a.show(top); a.send(q, store, { color: "ping" }); a.pulse(store);
  a.say("Take the nearest few. The top hit is similar, not always right, so keep more than one.");
  a.send(store, top, { color: "res" });
  a.say("Put them in the prompt and say: answer **only** from these, and cite them.");
  a.show(ans); a.send(top, ans, { color: "res" }); a.pulse(ans);
  a.say("If even the best score is below the floor, say 'I don't know', with no model call.");
  a.paint(top, "rose");
});
