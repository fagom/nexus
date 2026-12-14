anim("Circuit breaker", (a) => {
  const app = a.box(180, 270, { label: "service", color: "blue", w: 190 });
  const br = a.box(610, 270, { label: "breaker", sub: "closed", color: "green", w: 220, h: 110 });
  const dep = a.box(1070, 270, { label: "dependency", color: "teal", w: 220, h: 100 });
  const st = { g: br.g, label: br.g.querySelectorAll("text")[1] };
  const note = a.text(610, 440, "", { size: 30, mono: true });
  a.say("When a dependency fails, waiting on it ties up threads, and the failure **spreads** to you.");
  a.show([app, br, dep, note]); a.show([a.link(app, br), a.link(br, dep)]);
  a.say("**Closed**: calls pass through, and the breaker counts failures.");
  a.send(app, br); a.send(br, dep); a.send(dep, app, { color: "res" });
  a.paint(dep, "rose");
  for (let i = 1; i <= 3; i++) { a.send(app, dep, { color: "err", dur: 0.6 }); a.set(note, `failures: ${i}`, { color: "err" }); }
  a.say("Too many failures, say half of recent calls, and it **opens**.");
  a.set(st, "open"); a.paint(br, "rose");
  a.say("Now calls **fail at once**, without touching the dependency. You return a fallback instead.");
  a.send(app, br, { color: "ping" }); a.send(br, app, { color: "err", label: "fallback" }); a.send(app, br, { color: "ping" }); a.send(br, app, { color: "err" });
  a.say("After a wait it goes **half-open** and lets a few test calls through.");
  a.set(st, "half-open"); a.paint(br, "yellow"); a.paint(dep, "teal"); a.send(br, dep, { color: "ping", label: "probe" }); a.send(dep, br, { color: "res", label: "ok" });
  a.say("They succeed, so it **closes**. Had they failed, it would open again.");
  a.set(st, "closed"); a.paint(br, "green"); a.set(note, "recovered", { color: "res" });
  a.say("Combine it with timeouts, limited retries and **bulkheads**, so one dependency cannot use every thread.");
});
