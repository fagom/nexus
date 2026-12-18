anim("A deep agent", (a) => {
  const task = a.box(130, 250, { label: "task", color: "blue", w: 150 });
  const agent = a.box(450, 250, { label: "deep agent", sub: "model + tool loop", color: "violet", w: 270, h: 120 });
  const plan = a.box(850, 130, { label: "todo list", color: "teal", w: 220, h: 70 });
  const files = a.box(850, 230, { label: "files", color: "orange", w: 220, h: 70 });
  const sub = a.box(850, 330, { label: "subagents", color: "green", w: 220, h: 70 });
  const mine = a.box(850, 430, { label: "your tools", color: "slate", w: 220, h: 70 });
  const ok = a.box(450, 450, { label: "approval", sub: "interrupt_on", color: "rose", w: 260, h: 100 });
  a.say("A plain agent is a model and a tool loop. A **deep agent** adds a harness for long work.");
  a.show([task, agent]); a.show(a.link(task, agent));
  a.say("Built in: a **todo list** to plan, **files** for notes and bulky results, and **subagents** for isolated jobs.");
  a.show([plan, files, sub]); a.show([a.link(agent, plan), a.link(agent, files), a.link(agent, sub)]);
  a.say("Add your own tools next to them. All of it is one list the model chooses from.");
  a.show(mine); a.show(a.link(agent, mine));
  a.say("Mark risky tools with `interrupt_on`. The run **pauses** before they execute.");
  a.show(ok); a.show(a.link(agent, ok, { dashed: true, color: "err" })); a.pulse(ok);
  a.say("It is still a LangGraph graph: checkpoints, streaming and resume all work.");
  a.pulse(agent);
});
