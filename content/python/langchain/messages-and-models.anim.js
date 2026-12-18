anim("Messages and models", (a) => {
  const sys = a.box(190, 140, { label: "system", sub: "be brief", color: "slate", w: 230, h: 70 });
  const hum = a.box(190, 230, { label: "human", sub: "capital of France?", color: "blue", w: 230, h: 70 });
  const model = a.box(620, 190, { label: "chat model", sub: "stateless", color: "violet", w: 260, h: 120 });
  const ai = a.box(1000, 190, { label: "ai", sub: "Paris.", color: "green", w: 230, h: 90 });
  const use = a.text(1000, 330, "", { size: 26, mono: true, weight: 700 });
  const hist = a.box(620, 430, { label: "history grows each turn", sub: "you resend all of it", color: "orange", w: 420, h: 100 });
  a.say("A model takes a list of **messages**, each with a role: system, human, ai or tool.");
  a.show([sys, hum]); a.show(model); a.show([a.link(sys, model), a.link(hum, model)]);
  a.say("`invoke` is one interface for every provider. It returns an **AI message**.");
  a.send(hum, model); a.pulse(model); a.show(ai); a.show(a.link(model, ai));
  a.say("The reply reports `usage_metadata`: input and output tokens, which is what you pay for.");
  a.show(use); a.set(use, "in: 24  out: 3", { color: "res" });
  a.say("The model **remembers nothing**. For a conversation you send the whole history every call.");
  a.show(hist); a.pulse(hist);
  a.say("So input grows each turn, and trimming or summarising history controls cost.");
  a.set(use, "turn 5: in 62", { color: "err" });
});
