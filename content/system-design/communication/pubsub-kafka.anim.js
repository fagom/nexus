anim("Kafka: partitions and consumer groups", (a) => {
  const prod = a.box(120, 290, { label: "producer", color: "blue", w: 170 });
  const parts = [0, 1, 2].map((p) => ({
    name: a.text(330, 150 + p * 140, `P${p}`, { size: 28, mono: true, weight: 700 }),
    cells: a.cells(400, 150 + p * 140, ["0", "1", "2", "3", "4"], { w: 62, h: 56, gap: 6, size: 22 }),
  }));
  const cons = [0, 1, 2].map((i) => a.box(1070, 150 + i * 140, { label: `consumer ${i + 1}`, color: "green", w: 210 }));
  a.say("A Kafka **topic** is split into **partitions**. Each is an append-only log with numbered offsets.");
  a.show(prod); a.show(parts.map((p) => p.name));
  a.say("The message **key** picks the partition, so all events of one user stay **in order**.");
  const write = (p, i, label) => { a.send(prod, parts[p].cells[i], { label, dur: 0.6 }); a.show(parts[p].cells[i], { dur: 0.15 }); };
  write(0, 0, "ann"); write(1, 0, "bob"); write(2, 0, "cat"); write(0, 1, "ann"); write(1, 1, "bob"); write(0, 2, "ann");
  a.say("In a **consumer group**, each partition is read by exactly one consumer. That is the unit of parallelism.");
  a.show(cons);
  const links = cons.map((c, i) => a.link([710, 150 + i * 140], c));
  a.show(links);
  a.all(() => cons.forEach((c, i) => a.send(parts[i].cells[0], c, { color: "res" })));
  a.all(() => parts.forEach((p) => a.paint(p.cells[0], "green")));
  a.say("Reading does **not delete** anything. Each group just remembers its offset, so others can replay.");
  write(2, 1, "cat"); write(0, 3, "ann");
  a.say("A consumer dies. The group **rebalances**: another takes over its partition from the last committed offset.");
  a.all(() => { a.dim(cons[1]); a.paint(cons[1], "rose"); a.hide(links[1]); });
  const take = a.link([710, 290], cons[2], { color: "ping" });
  a.show(take);
  a.send(parts[1].cells[1], cons[2], { color: "ping", label: "from 1" });
  a.say("More consumers than partitions would sit **idle**, so choose the partition count with growth in mind.");
  a.pulse(parts.map((p) => p.name));
});
