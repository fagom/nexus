anim("Hooks in plugins", (a) => {
  const call = a.box(130, 250, { label: "tool call", sub: "Bash: rm -rf /", color: "slate", w: 260, h: 100, size: 22 });
  const mat = a.box(500, 250, { label: "matcher", sub: "Bash matches", color: "violet", w: 230, h: 100, size: 22 });
  const hook = a.box(850, 250, { label: "guard script", sub: "event JSON on stdin", color: "orange", w: 280, h: 100, size: 22 });
  const ok = a.box(1180, 130, { label: "exit 0", sub: "allow", color: "green", w: 180, h: 80 });
  const no = a.box(1180, 380, { label: "exit 2", sub: "block + stderr to Claude", color: "rose", w: 230, h: 90, size: 20 });
  const data = a.box(560, 480, { label: "${CLAUDE_PLUGIN_DATA}", sub: "state survives updates", color: "teal", w: 340, h: 90, size: 20 });
  a.say("A matcher picks which tool calls trigger a hook. Narrow matchers keep hooks cheap.");
  a.show([call, mat]); a.show(a.link(call, mat, { arrow: true })); a.pulse(mat);
  a.say("The guard receives the event as JSON and answers with an exit code.");
  a.show(hook); a.show(a.link(mat, hook, { arrow: true }));
  a.show([ok, no]); a.show([a.link(hook, ok, { arrow: true }), a.link(hook, no, { arrow: true })]); a.pulse(no);
  a.say("Exit 2 blocks, and the message tells Claude what to do instead.");
  a.say("State goes in the data directory, because the plugin root is replaced on update.");
  a.show(data); a.pulse(data);
});
