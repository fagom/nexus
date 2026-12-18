anim("Prompt management", (a) => {
  const v = [a.box(170, 130, { label: "v1", color: "slate", w: 120, h: 60 }), a.box(170, 210, { label: "v2", color: "slate", w: 120, h: 60 }), a.box(170, 290, { label: "v3", color: "slate", w: 120, h: 60 })];
  const prod = a.box(560, 170, { label: "production", sub: "label", color: "green", w: 220, h: 80 });
  const stg = a.box(560, 330, { label: "staging", sub: "label", color: "orange", w: 220, h: 80 });
  const app = a.box(960, 170, { label: "app", sub: "asks for 'production'", color: "violet", w: 250, h: 90 });
  const tr = a.box(960, 400, { label: "traces by version", sub: "score, cost, latency", color: "teal", w: 290, h: 100 });
  a.say("Every edit is a **new version**. Old versions never change, so any answer can be reproduced.");
  a.show(v[0]); a.show(v[1], { stagger: 0.3 });
  a.say("The app asks for a **label**, not a number. A label points at one version.");
  a.show([prod, app]); a.show(a.link(prod, v[0], { dashed: true })); a.show(a.link(app, prod));
  a.say("Test the new version on staging first.");
  a.show([v[2], stg]); a.show(a.link(stg, v[2], { dashed: true })); a.pulse(stg);
  a.say("Release is **moving the label**. No deploy, and rollback is moving it back.");
  a.show(a.link(prod, v[2], { color: "res", width: 4 })); a.paint(v[2], "green"); a.pulse(prod);
  a.say("Record the version on every trace, so you can compare quality and cost by version.");
  a.show(tr); a.show(a.link(app, tr)); a.pulse(tr);
});
