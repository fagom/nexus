anim("Notification system", (a) => {
  const src = a.box(130, 270, { label: "services", color: "slate", w: 160 });
  const api = a.box(400, 270, { label: "notify API", sub: "prefs · dedupe", color: "green", w: 210 });
  const names = ["push", "email", "SMS"];
  const queues = names.map((n, i) => a.box(700, 130 + i * 140, { label: `${n} queue`, color: "orange", w: 190 }));
  const prov = names.map((n, i) => a.box(1060, 130 + i * 140, { label: `${n} provider`, color: "teal", w: 220 }));
  a.say("Many services want to reach users. A shared **notification service** handles channels, preferences and retries.");
  a.show([src, api]); a.show(a.link(src, api));
  a.say("It checks what the user **opted into**, drops duplicates, and puts a job on a queue per channel.");
  a.show(queues); a.show(queues.map((q) => a.link(api, q)));
  a.send(src, api, { label: "order shipped" });
  a.pulse(api);
  a.all(() => { a.send(api, queues[0], { color: "data" }); a.send(api, queues[1], { color: "data" }); });
  a.say("Workers drain each queue at the rate the **provider** allows.");
  a.show(prov); a.show(queues.map((q, i) => a.link(q, prov[i])));
  a.all(() => { a.send(queues[0], prov[0], { color: "res" }); a.send(queues[1], prov[1], { color: "res" }); });
  a.say("The email provider goes down. Only the **email** queue grows; push and SMS carry on.");
  a.paint(prov[1], "rose");
  for (let i = 0; i < 3; i++) { a.send(api, queues[1], { color: "data", dur: 0.5 }); a.send(queues[1], prov[1], { color: "err", dur: 0.5 }); }
  a.paint(queues[1], "rose");
  a.send(queues[0], prov[0], { color: "res" });
  a.say("Jobs retry with **backoff**. After too many failures they move to a dead-letter queue for a person to check.");
  a.paint(prov[1], "teal"); a.paint(queues[1], "orange");
  a.send(queues[1], prov[1], { color: "res", label: "delivered" });
});
