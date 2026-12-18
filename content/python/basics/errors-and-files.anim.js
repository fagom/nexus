anim("Errors and files", (a) => {
  const t = a.box(200, 170, { label: "try", sub: "open, parse", color: "blue", w: 220, h: 100 });
  const e = a.box(560, 170, { label: "except ValueError", color: "rose", w: 300 });
  const f = a.box(920, 170, { label: "finally", sub: "always runs", color: "slate", w: 240, h: 100 });
  const file = a.box(200, 400, { label: "data.json", shape: "db", color: "teal", w: 160, h: 110 });
  const st = a.text(640, 520, "", { size: 30, mono: true, weight: 700 });
  a.say("An exception **stops the normal flow** and travels up until something handles it.");
  a.show([t, e, f]); a.show([a.link(t, e), a.link(e, f)]);
  a.send(t, e, { color: "err", label: "ValueError" }); a.paint(e, "orange");
  a.say("Catch the **narrowest** error you can recover from. A bare `except` hides bugs.");
  a.pulse(e); a.show(st); a.set(st, "handled: bad input", { color: "res" });
  a.say("`finally` runs whether or not an error happened. It is for cleanup.");
  a.pulse(f);
  a.say("`with open(...)` is cleanup built in: the file is closed even if an error escapes.");
  a.show(file); a.paint(file, "green"); a.set(st, "file closed", { color: "res" });
  a.say("Read text, `json` and `csv` with the standard library, and raise your own errors with a clear message.");
  a.pulse(file);
});
