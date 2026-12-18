anim("Messages and models", (a) => {
  const you = a.box(130, 250, { label: "your code", sub: "owns the history", color: "blue", w: 230, h: 100 });
  const api = a.box(510, 250, { label: "POST /v1/messages", sub: "model, max_tokens, messages", color: "violet", w: 330, h: 100, size: 22 });
  const blocks = a.box(950, 130, { label: "content blocks", sub: "text, tool_use, thinking", color: "green", w: 300, h: 90, size: 22 });
  const reason = a.box(950, 300, { label: "stop_reason", sub: "check this first", color: "orange", w: 300, h: 90 });
  const usage = a.box(950, 470, { label: "usage", sub: "tokens in and out", color: "slate", w: 300, h: 90 });
  const note = a.text(500, 560, "", { size: 26, mono: true, weight: 700 });
  a.say("Every call is one request to one endpoint: a model, a max_tokens cap and the whole conversation.");
  a.show([you, api]); a.show(a.link(you, api, { arrow: true })); a.pulse(api);
  a.say("The reply is a list of typed content blocks, so join the text blocks instead of reading the first.");
  a.show(blocks); a.show(a.link(api, blocks, { arrow: true }));
  a.say("stop_reason says why it ended. max_tokens means cut off, refusal means declined, tool_use means run a tool.");
  a.show(reason); a.show(a.link(api, reason, { arrow: true })); a.pulse(reason);
  a.show(usage); a.show(a.link(api, usage, { arrow: true }));
  a.say("Nothing is remembered between calls. You append the assistant's blocks and resend everything.");
  a.show(note); a.set(note, "stateless: you send the history", { color: "res" });
});
