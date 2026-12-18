anim("Debugging plugins", (a) => {
  const s1 = a.box(100, 120, { label: "1 marketplace added", sub: "marketplace list", color: "blue", w: 250, h: 80, size: 20 });
  const s2 = a.box(100, 250, { label: "2 installed", sub: "plugin list", color: "violet", w: 250, h: 80, size: 22 });
  const s3 = a.box(100, 380, { label: "3 enabled at scope", sub: "local > project > user", color: "orange", w: 250, h: 80, size: 20 });
  const s4 = a.box(480, 250, { label: "4 loaded, no errors", sub: "Errors tab, validate", color: "green", w: 270, h: 90, size: 20 });
  const s5 = a.box(480, 400, { label: "5 reloaded", sub: "/reload-plugins", color: "teal", w: 270, h: 80, size: 22 });
  const ex = a.box(900, 250, { label: "hook exit code", sub: "0 ok, 2 block, 126/127 broken", color: "rose", w: 330, h: 110, size: 20 });
  a.say("Walk the chain in order and stop at the first broken link.");
  a.show([s1, s2, s3]); a.pulse(s1);
  a.show([s4, s5]); a.show([a.link(s1, s2, { arrow: true }), a.link(s2, s3, { arrow: true }), a.link(s3, s4, { arrow: true }), a.link(s4, s5, { arrow: true })]);
  a.say("validate, list and details each answer a different question.");
  a.pulse(s4);
  a.say("For hooks, the exit code separates a block from a crash from a script that never started.");
  a.show(ex); a.show(a.link(s4, ex, { arrow: true })); a.pulse(ex);
});
