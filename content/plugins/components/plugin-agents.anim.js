anim("Agents in plugins", (a) => {
  const main = a.box(130, 250, { label: "main session", sub: "sees descriptions", color: "blue", w: 270, h: 110, size: 22 });
  const ag = a.box(560, 250, { label: "deploy-tools:reviewer", sub: "own context, tools: Read, Grep", color: "violet", w: 340, h: 110, size: 20 });
  const sum = a.box(1000, 250, { label: "summary back", sub: "not the transcript", color: "green", w: 260, h: 100, size: 22 });
  const ign = a.box(560, 450, { label: "ignored in plugins", sub: "permissionMode, hooks, mcpServers, initialPrompt", color: "rose", w: 460, h: 100, size: 20 });
  a.say("The main session reads each agent's description and delegates when it matches.");
  a.show([main, ag]); a.show(a.link(main, ag, { arrow: true })); a.pulse(ag);
  a.say("The agent works in its own context with only the tools its list allows, then returns a summary.");
  a.show(sum); a.show(a.link(ag, sum, { arrow: true }));
  a.say("A plugin agent cannot grant itself more: four front matter fields are ignored.");
  a.show(ign); a.pulse(ign);
});
