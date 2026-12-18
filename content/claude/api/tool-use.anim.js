anim("Tool use", (a) => {
  const model = a.box(150, 150, { label: "Claude", sub: "asks, never runs", color: "violet", w: 230, h: 90 });
  const defs = a.box(150, 400, { label: "tool definitions", sub: "name, description, schema", color: "blue", w: 290, h: 100, size: 22 });
  const call = a.box(560, 150, { label: "tool_use", sub: "id t1, get_weather", color: "orange", w: 260, h: 90 });
  const check = a.box(560, 330, { label: "validate input", sub: "never trust arguments", color: "rose", w: 280, h: 90, size: 22 });
  const run = a.box(560, 500, { label: "your code runs it", sub: "least privilege", color: "green", w: 280, h: 90, size: 22 });
  const res = a.box(980, 330, { label: "tool_result", sub: "same id, one message", color: "teal", w: 280, h: 100, size: 22 });
  a.say("You send tool definitions: a name, a description of when to use it, and an input schema.");
  a.show([model, defs]); a.show(a.link(defs, model, { arrow: true }));
  a.say("When it needs one, the reply stops with tool_use and a block holding an id and the input.");
  a.show(call); a.show(a.link(model, call, { arrow: true })); a.pulse(call);
  a.say("Your code checks the arguments first. The schema guides the model but does not make it safe.");
  a.show(check); a.show(a.link(call, check, { arrow: true })); a.pulse(check);
  a.say("Then it runs the tool. A failure is not a crash: it becomes a result with is_error.");
  a.show(run); a.show(a.link(check, run, { arrow: true }));
  a.say("All results go back in one user message, each with the matching tool_use_id.");
  a.show(res); a.show(a.link(run, res, { arrow: true })); a.show(a.link(res, model, { arrow: true, dashed: true })); a.pulse(res);
});
