anim("Tools", (a) => {
  const fn = a.box(170, 170, { label: "@tool convert", sub: "amount, currency", color: "violet", w: 270, h: 100 });
  const sch = a.box(170, 360, { label: "schema + docstring", sub: "what the model sees", color: "slate", w: 290, h: 100 });
  const model = a.box(620, 260, { label: "model", color: "orange", w: 190 });
  const run = a.box(1000, 160, { label: "you run it", sub: "validate, execute", color: "blue", w: 250, h: 100 });
  const res = a.box(1000, 360, { label: "ToolMessage", sub: "id matches the call", color: "green", w: 270, h: 100 });
  a.say("`@tool` turns a function into a **tool**: a name, a description and a typed schema.");
  a.show([fn, sch]); a.show(a.link(fn, sch));
  a.say("The model never runs your code. It only sees the schema.");
  a.show(model); a.send(sch, model);
  a.say("It replies with a **tool call**: a name, arguments and an id.");
  a.pulse(model); a.show(run); a.send(model, run, { color: "ping", label: "call" });
  a.say("**You** check the arguments and execute. A bad call returns an error message, not a crash.");
  a.pulse(run); a.show(res); a.send(run, res);
  a.say("The result goes back as a `ToolMessage` with the same id, and the model writes the final answer.");
  a.send(res, model, { color: "res" }); a.pulse(model);
});
