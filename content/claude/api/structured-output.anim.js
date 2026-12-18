anim("Structured output", (a) => {
  const schema = a.box(150, 200, { label: "JSON schema", sub: "additionalProperties: false", color: "blue", w: 300, h: 100, size: 22 });
  const api = a.box(560, 200, { label: "model + constraint", sub: "output_config.format", color: "violet", w: 290, h: 100, size: 22 });
  const reply = a.box(960, 200, { label: "valid JSON", sub: "shape guaranteed", color: "green", w: 260, h: 100 });
  const stop = a.box(560, 400, { label: "stop_reason first", sub: "refusal, max_tokens", color: "orange", w: 290, h: 90, size: 22 });
  const check = a.box(960, 400, { label: "your checks", sub: "ranges, sums, ids", color: "rose", w: 260, h: 90 });
  const note = a.text(560, 560, "", { size: 26, mono: true, weight: 700 });
  a.say("You hand over a schema, and the API constrains the reply to match it.");
  a.show([schema, api]); a.show(a.link(schema, api, { arrow: true })); a.pulse(api);
  a.say("The reply is valid JSON of that shape, so no fences, no stray sentences, no parse errors.");
  a.show(reply); a.show(a.link(api, reply, { arrow: true }));
  a.say("But a refusal or a truncated reply can still break the shape. Check stop_reason before parsing.");
  a.show(stop); a.show(a.link(api, stop, { arrow: true, dashed: true })); a.pulse(stop);
  a.say("Valid shape is not a true answer. Ranges, sums and ids are yours to check, and failures can be retried with feedback.");
  a.show(check); a.show(a.link(reply, check, { arrow: true }));
  a.show(note); a.set(note, "shape: API   meaning: you", { color: "res" });
});
