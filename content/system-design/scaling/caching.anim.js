anim("Cache-aside and the stampede", (a) => {
  const app = a.box(200, 280, { label: "app", color: "green", w: 170, h: 110 });
  const cache = a.box(640, 130, { label: "cache", sub: "empty", color: "rose", w: 220 });
  const db = a.box(640, 430, { label: "database", shape: "db", color: "violet", w: 210, h: 120 });
  const cv = { g: cache.g, label: cache.g.querySelectorAll("text")[1] };
  const ms = a.text(1050, 280, "", { size: 40, mono: true, weight: 800 });
  a.say("**Cache-aside**: the app looks in the cache first, and only goes to the database on a miss.");
  a.show([app, cache, db, ms]); a.show([a.link(app, cache), a.link(app, db)]);
  a.send(app, cache, { color: "ping", label: "get" }); a.send(cache, app, { color: "err", label: "miss" });
  a.send(app, db, { color: "data" }); a.send(db, app, { color: "res" }); a.set(ms, "40 ms", { color: "ping" });
  a.send(app, cache, { color: "data", label: "set, TTL 60s" }); a.set(cv, "product:7");
  a.say("The next reads are answered from **memory**, many times faster.");
  for (let i = 0; i < 3; i++) { a.send(app, cache, { dur: 0.4 }); a.send(cache, app, { color: "res", dur: 0.4 }); }
  a.set(ms, "1 ms", { color: "res" });
  a.say("On a write, update the database, then **delete** the cached copy so it is reloaded.");
  a.send(app, db, { label: "new price" }); a.send(app, cache, { color: "err", label: "delete" }); a.set(cv, "empty");
  a.say("A very popular key expires. Thousands of requests miss **together** and hit the database: a **stampede**.");
  for (let i = 0; i < 6; i++) a.send(app, db, { color: "err", dur: 0.35 });
  a.paint(db, "rose"); a.set(ms, "timeouts", { color: "err" });
  a.say("Fix: let **one** request reload while the others wait or get the stale value. Vary TTLs too.");
  a.paint(db, "violet"); a.send(app, db, { color: "data", label: "one" }); a.send(db, app, { color: "res" }); a.send(app, cache, { color: "data" }); a.set(cv, "product:7");
  a.set(ms, "1 ms", { color: "res" });
});
