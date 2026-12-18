anim("Cost and latency", (a) => {
  const calls = a.cells(160, 130, ["10", "23", "36", "49", "62"], { color: "blue", w: 90 });
  const price = a.box(260, 300, { label: "price table", sub: "per million tokens, dated", color: "violet", w: 320, h: 100 });
  const split = [a.bar(640, 260, 420, { color: "rose", value: 0, label: "writer" }), a.bar(640, 310, 420, { color: "blue", value: 0, label: "rewriter" }), a.bar(640, 360, 420, { color: "teal", value: 0, label: "router" })];
  const p = a.text(640, 470, "", { size: 28, mono: true, weight: 700 });
  a.say("Every reply reports tokens. A chat resends its history, so input **grows each turn**.");
  a.show(calls); a.pulse(calls);
  a.say("Cost is tokens times price per million, with output priced higher than input.");
  a.show(price); a.show(split); a.send(calls[4], price);
  a.say("Add it up **by step**, model and user to see where the money goes.");
  a.grow(split[0], 0.81); a.grow(split[1], 0.05); a.grow(split[2], 0.04);
  a.say("The biggest step first. Optimising a 4% step is a waste of an afternoon.");
  a.pulse(split[0]);
  a.say("For latency, report **p50 and p95**, never the average. The tail is what users feel.");
  a.show(p); a.set(p, "mean 1.9 s · p50 1.15 s · p95 5.6 s", { color: "res" });
});
