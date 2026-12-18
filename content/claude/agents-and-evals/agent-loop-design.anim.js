anim("Agent loop design", (a) => {
  const task = a.box(130, 130, { label: "task", sub: "the prompt", color: "blue", w: 200, h: 80 });
  const model = a.box(480, 130, { label: "model turn", sub: "tools or answer?", color: "violet", w: 250, h: 90 });
  const tools = a.box(850, 130, { label: "run tools", sub: "append results", color: "green", w: 240, h: 90 });
  const guard = a.box(480, 340, { label: "guard", sub: "turns, tokens, repeats", color: "orange", w: 270, h: 90 });
  const done = a.box(130, 340, { label: "done", sub: "no more tool calls", color: "teal", w: 200, h: 80 });
  const stop = a.box(850, 340, { label: "stopped", sub: "stuck / budget / turn_limit", color: "rose", w: 290, h: 90, size: 22 });
  const ask = a.box(850, 520, { label: "approve?", sub: "risky tools ask a human", color: "yellow", w: 290, h: 90, size: 22 });
  a.say("An agent is a loop: the model asks for tools, your code runs them, and the results go back.");
  a.show([task, model, tools]); a.show(a.link(task, model, { arrow: true })); a.show(a.link(model, tools, { arrow: true })); a.show(a.link(tools, model, { arrow: true, dashed: true }));
  a.say("The happy exit: the model answers without asking for tools.");
  a.show(done); a.show(a.link(model, done, { arrow: true })); a.pulse(done);
  a.say("But you cannot rely on that alone, so a guard counts turns, tokens and identical repeated calls.");
  a.show(guard); a.show(a.link(model, guard, { arrow: true })); a.pulse(guard);
  a.say("When it trips, the run stops with a named status, so a cut-off run is never mistaken for an answer.");
  a.show(stop); a.show(a.link(guard, stop, { arrow: true })); a.pulse(stop);
  a.say("Risky tools, like sending email or issuing refunds, ask for approval first. A declined call never runs.");
  a.show(ask); a.show(a.link(tools, ask, { arrow: true, dashed: true })); a.pulse(ask);
});
