anim("Comprehensions", (a) => {
  const inp = a.cells(220, 170, [1, 2, 3, 4, 5], { color: "blue" });
  const out = a.cells(220, 380, ["", "", "", "", ""], { color: "slate" });
  const code = a.text(640, 520, "[x * x for x in nums if x % 2]", { size: 30, mono: true, weight: 700, color: "violet" });
  a.say("A comprehension builds a new collection from an old one in a single expression.");
  a.show(inp); a.show(code);
  a.say("**Map**: one output for every input.");
  a.show(out);
  a.say("**Filter**: the `if` keeps only some. Even numbers are dropped.");
  a.paint([inp[1], inp[3]], "rose"); a.dim([inp[1], inp[3]]);
  a.send(inp[0], out[0], { label: "1" }); a.set(out[0], "1"); a.paint(out[0], "green");
  a.send(inp[2], out[1], { label: "9" }); a.set(out[1], "9"); a.paint(out[1], "green");
  a.send(inp[4], out[2], { label: "25" }); a.set(out[2], "25"); a.paint(out[2], "green");
  a.say("The same shape builds dicts `{k: v}`, sets `{x}` and lazy **generators** `(x)`.");
  a.pulse(code);
  a.say("If it needs more than one idea, write a loop. Readability wins.");
});
