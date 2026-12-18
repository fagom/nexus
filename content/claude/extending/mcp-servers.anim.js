anim("MCP servers", (a) => {
  const cc = a.box(150, 260, { label: "Claude Code", sub: "MCP client", color: "blue", w: 250, h: 100 });
  const stdio = a.box(620, 130, { label: "stdio server", sub: "local process you run", color: "green", w: 290, h: 90, size: 22 });
  const http = a.box(620, 400, { label: "HTTP server", sub: "remote, with sign-in", color: "violet", w: 290, h: 90, size: 22 });
  const file = a.box(1060, 260, { label: ".mcp.json", sub: "shared, ${TOKEN} not secrets", color: "orange", w: 300, h: 100, size: 22 });
  const name = a.text(640, 570, "", { size: 26, mono: true, weight: 700 });
  a.say("MCP lets a server offer tools to Claude Code in one standard shape.");
  a.show(cc);
  a.say("A stdio server is a local process Claude Code starts. Treat it like installed software.");
  a.show(stdio); a.show(a.link(cc, stdio, { arrow: true }));
  a.say("An HTTP server is a remote service, usually with its own sign-in.");
  a.show(http); a.show(a.link(cc, http, { arrow: true })); a.pulse(http);
  a.say("The project file shares servers with the team. Secrets come from environment variables.");
  a.show(file); a.show(a.link(file, cc, { arrow: true, dashed: true }));
  a.show(name); a.set(name, "mcp__github__create_issue", { color: "res" });
  a.say("Every tool is named mcp__server__tool, and rules, hooks and subagents use that exact name.");
  a.set(name, "allow narrowly · treat results as untrusted", { color: "ping" });
});
