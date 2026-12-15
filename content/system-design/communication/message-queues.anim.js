anim("Message queues", (a) => {
  const prod = a.box(130, 250, { label: "producer", color: "blue", w: 170 });
  const q = a.zone(600, 250, 520, 130, "queue", { color: "orange" });
  const slots = [0, 1, 2, 3, 4, 5].map((i) => a.box(400 + i * 80, 262, { label: String(i + 1), color: "orange", w: 64, h: 60 }));
  const w = [0, 1].map((i) => a.box(1080, 170 + i * 160, { label: `worker ${i + 1}`, color: "green", w: 180 }));
  const dlq = a.box(600, 480, { label: "dead-letter queue", color: "rose", w: 280 });
  a.say("The producer drops work into a queue and **moves on**. Workers process it at their own pace.");
  a.show([prod, q, w[0]]);
  [0, 1, 2, 3, 4, 5].forEach((i) => { a.send(prod, slots[i], { dur: 0.35 }); a.show(slots[i], { dur: 0.15 }); });
  a.say("A burst just makes the queue **longer**. Nothing is lost and nothing is overloaded.");
  a.send(slots[0], w[0], { color: "data" }); a.hide(slots[0]);
  a.say("Too slow? **Add a worker**. They share the queue.");
  a.show(w[1]);
  a.all(() => { a.send(slots[1], w[0], { color: "data" }); a.send(slots[2], w[1], { color: "data" }); a.hide([slots[1], slots[2]]); });
  a.say("A worker must **acknowledge** when done. If it crashes first, the message is delivered **again**.");
  a.send(slots[3], w[1], { color: "data", label: "#4" }); a.hide(slots[3]);
  a.paint(w[1], "rose");
  a.send(w[1], slots[3], { color: "err", label: "no ack" }); a.show(slots[3]);
  a.send(slots[3], w[0], { color: "data", label: "#4 again" }); a.hide(slots[3]);
  a.say("So handlers must be **idempotent**: doing the same message twice has the same effect as once.");
  a.paint(w[1], "green"); a.send(w[0], slots[3], { color: "res", label: "ack" });
  a.say("A message that always fails goes to a **dead-letter queue**, so it cannot block the rest.");
  a.show(dlq);
  for (let i = 0; i < 3; i++) { a.send(slots[4], w[0], { color: "err", dur: 0.5 }); a.pulse(w[0]); }
  a.send(slots[4], dlq, { color: "err", label: "#5" }); a.hide(slots[4]);
});
