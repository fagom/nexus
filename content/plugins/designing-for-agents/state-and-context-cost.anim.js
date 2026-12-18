anim("State and context cost", (a) => {
  const desc = a.box(130, 150, { label: "descriptions", sub: "in context every turn", color: "orange", w: 300, h: 100, size: 22 });
  const cost = a.box(560, 150, { label: "standing cost", sub: "chars / 4 = tokens", color: "rose", w: 280, h: 100, size: 22 });
  const root = a.box(130, 400, { label: "plugin root", sub: "replaced on update", color: "slate", w: 270, h: 100, size: 22 });
  const data = a.box(560, 400, { label: "${CLAUDE_PLUGIN_DATA}", sub: "survives updates", color: "green", w: 320, h: 100, size: 20 });
  const mig = a.box(1010, 400, { label: "migrate on read", sub: "v0 -> v1 -> v2", color: "violet", w: 270, h: 100, size: 22 });
  a.say("Every enabled plugin charges its descriptions to every turn. Keep that cost visible and small.");
  a.show([desc, cost]); a.show(a.link(desc, cost, { arrow: true })); a.pulse(cost);
  a.say("The plugin root is replaced on update, so state written there is lost.");
  a.show(root); a.pulse(root);
  a.say("State goes in the data directory, read defensively and written by temp file then rename.");
  a.show(data); a.show(a.link(root, data, { arrow: true, dashed: true })); a.pulse(data);
  a.say("Store a version and migrate old data forward in small steps. Refuse data from the future.");
  a.show(mig); a.show(a.link(data, mig, { arrow: true }));
});
