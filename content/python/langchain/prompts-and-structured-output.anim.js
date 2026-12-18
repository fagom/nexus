anim("Prompts and structured output", (a) => {
  const tpl = a.box(180, 160, { label: "template", sub: "{language}, {question}", color: "violet", w: 290, h: 100 });
  const vars = a.box(180, 330, { label: "variables", sub: "French, hello", color: "blue", w: 240, h: 90 });
  const msgs = a.box(560, 245, { label: "messages", color: "teal", w: 200 });
  const model = a.box(860, 245, { label: "model", color: "orange", w: 170 });
  const schema = a.box(1100, 130, { label: "Ticket schema", sub: "category, urgency", color: "slate", w: 240, h: 100 });
  const obj = a.box(1000, 430, { label: "Ticket(billing, 2)", sub: "validated object", color: "green", w: 330, h: 100 });
  a.say("A **template** has named blanks. Filling them gives a list of messages.");
  a.show([tpl, vars, msgs]); a.send(vars, msgs); a.send(tpl, msgs); a.pulse(msgs);
  a.say("Pipe pieces together: `prompt | model | parser`. Each step takes the previous output.");
  a.show(model); a.show([a.link(msgs, model)]); a.send(msgs, model);
  a.say("A missing variable fails at once with a clear error, before any model call.");
  a.paint(vars, "rose"); a.paint(vars, "blue");
  a.say("For data, give the model a **schema**. It must answer in that shape.");
  a.show(schema); a.show(a.link(schema, model, { dashed: true }));
  a.say("The reply is parsed and **validated** into an object. A wrong value raises an error.");
  a.show(obj); a.send(model, obj, { color: "res" }); a.pulse(obj);
});
