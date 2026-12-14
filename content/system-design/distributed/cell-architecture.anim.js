anim("Cells and blast radius", (a) => {
  const router = a.box(640, 110, { label: "thin cell router", color: "orange", w: 260 });
  const cells = [0, 1, 2, 3].map((i) => {
    const x = 200 + i * 293;
    return { zone: a.zone(x, 380, 260, 260, `cell ${i + 1}`, { color: "slate" }), app: a.box(x, 340, { label: "app", color: "green", w: 180, h: 70 }), db: a.box(x, 450, { label: "db", shape: "db", color: "violet", w: 180, h: 80 }) };
  });
  const users = a.text(640, 545, "each customer lives in one cell", { size: 24, color: "muted" });
  a.say("A **cell** is a complete copy of the service with its own data, serving a slice of the customers.");
  a.show([router, ...cells.map((c) => c.zone), ...cells.map((c) => c.app), ...cells.map((c) => c.db), users]);
  a.show(cells.map((c) => a.link(router, c.app)));
  a.all(() => cells.forEach((c) => a.send(router, c.app)));
  a.say("A bad deploy or a poison request breaks **one cell**.");
  a.all(() => { a.paint(cells[1].app, "rose"); a.paint(cells[1].db, "rose"); });
  a.send(router, cells[1].app, { color: "err", label: "poison" });
  a.say("Three quarters of customers never notice. The **blast radius** is one cell, not the whole service.");
  a.all(() => [0, 2, 3].forEach((i) => a.send(router, cells[i].app, { color: "res" })));
  a.say("Deploy **one cell at a time**, watch it, and stop the rollout if it misbehaves.");
  a.all(() => { a.paint(cells[1].app, "green"); a.paint(cells[1].db, "violet"); });
  cells.forEach((c) => { a.paint(c.app, "teal", { dur: 0.5 }); a.wait(0.4); });
  a.say("Cells share nothing, and the router stays **simple**, because everything depends on it.");
  a.pulse(router);
});
