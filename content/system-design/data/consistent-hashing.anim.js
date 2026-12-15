anim("Consistent hashing", (a) => {
  const colors = { A: "blue", B: "green", C: "orange", D: "violet" };
  // Part 1: modulo
  const keys = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12];
  const servers = [0, 1, 2].map((i) => a.box(330 + i * 310, 430, { label: `server ${i}`, sub: `mod 3 = ${i}`, w: 200 }));
  const spare = a.box(1180, 430, { label: "server 3", sub: "new", color: "violet", w: 150 });
  const dots = keys.map((k, i) => a.box(150 + i * 89, 150, { label: `k${k}`, shape: "circle", w: 68, color: "slate", size: 22 }));

  a.say("The simple way to share keys between servers: **hash(key) mod N**.");
  a.show(servers);
  a.show(dots, { stagger: 0.06 });
  a.say("With 3 servers each key has one home, and the load is even.");
  a.all(() => dots.forEach((d, i) => a.move(d, 330 + (keys[i] % 3) * 310 + (Math.floor(i / 3) - 1.5) * 72, 280)));
  a.say("Now add a **fourth server**. N changes, so almost every answer changes.");
  a.show(spare);
  const moved = keys.filter((k) => k % 3 !== k % 4);
  a.paint(dots.filter((_, i) => moved.includes(keys[i])), "err");
  a.pulse(dots.filter((_, i) => moved.includes(keys[i])));
  a.say(`**${moved.length} of ${keys.length}** keys must move. In a cache, that is a wave of misses hitting the database.`);
  a.read();
  a.hide([...dots, ...servers, spare]);

  // Part 2: the ring
  const ring = a.ring(640, 320, 210);
  const node = (name, deg) => {
    const [x, y] = ring.at(deg);
    return { ...a.box(x, y, { label: name, shape: "circle", w: 76, color: colors[name], size: 28 }), deg };
  };
  const nodes = [node("A", 30), node("B", 150), node("C", 270)];
  const angles = [60, 95, 120, 175, 210, 245, 300, 350, 10];
  const owner = (deg, list) => [...list].sort((p, q) => p.deg - q.deg).find((n) => n.deg >= deg) ?? [...list].sort((p, q) => p.deg - q.deg)[0];
  const tint = { A: "req", B: "res", C: "ping", D: "data" };
  const name = (n) => (n === nodes[0] ? "A" : n === nodes[1] ? "B" : n === nodes[2] ? "C" : "D");
  const pts = angles.map((deg) => a.dot(...ring.at(deg), { color: "muted", r: 12 }));

  a.say("Instead, put servers and keys on the **same ring**, each at the position of its hash.");
  a.show(ring);
  a.show(nodes, { stagger: 0.3 });
  a.show(pts, { stagger: 0.12 });
  a.say("A key belongs to the **first server clockwise** from it.");
  angles.forEach((deg, i) => a.paint(pts[i], tint[name(owner(deg, nodes))], { dur: 0.25 }));
  a.say("Add server **D**. It takes over only the keys between itself and the server before it.");
  const d = node("D", 215);
  a.show(d, { dur: 0.8 });
  const all = [...nodes, d];
  const taken = angles.map((deg, i) => [deg, i]).filter(([deg]) => name(owner(deg, all)) === "D");
  a.all(() => taken.forEach(([, i]) => { a.paint(pts[i], "data"); a.pulse(pts[i]); }));
  a.say(`Only **${taken.length} of ${angles.length}** keys moved. On average it is about 1 in N, and every other key stays put.`);
  a.wait(3);
  a.say("With one point each, the arcs are uneven. Real systems give every server **100 or more points** on the ring.");
  const virtual = [0, 45, 75, 105, 135, 190, 230, 255, 285, 320, 335].map((deg, i) =>
    a.dot(...ring.at(deg, 246), { color: ["req", "res", "ping", "data"][(i * 3) % 4], r: 9 }));
  a.show(virtual, { stagger: 0.1 });
  a.say("The ring balances **keys, not traffic**: one very popular key still lands on one server.");
  const hot = a.dot(...ring.at(175), { color: "err", r: 18 });
  a.show(hot);
  a.pulse(hot);
  a.pulse(hot);
});
