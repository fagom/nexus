anim("Functions", (a) => {
  const sig = a.box(300, 160, { label: "def fee(amount, *, rate=0.02)", color: "violet", w: 520, h: 76, size: 24 });
  const arg = a.box(150, 330, { label: "1000", color: "blue", w: 130 });
  const kw = a.box(330, 330, { label: "rate=0.03", color: "orange", w: 190 });
  const res = a.box(700, 330, { label: "30.0", color: "green", w: 150 });
  const fn = a.box(980, 160, { label: "apply(fn, 5)", color: "teal", w: 270 });
  const cl = a.box(980, 360, { label: "counter()", sub: "remembers n", color: "slate", w: 270, h: 110 });
  a.say("A **signature** says what the function needs. Write it before the body.");
  a.show(sig);
  a.say("Positional arguments by order, and **keyword-only** after `*`, so calls read clearly.");
  a.show([arg, kw]); a.send(arg, res); a.send(kw, res); a.show(res);
  a.say("Never use a mutable default like `items=[]`: it is created **once** and shared.");
  a.paint(sig, "rose"); a.pulse(sig); a.paint(sig, "violet");
  a.say("Functions are **values**: pass them in, return them, store them.");
  a.show(fn); a.pulse(fn);
  a.say("A **closure** keeps the variables it was made with, even after the outer function returns.");
  a.show(cl); a.pulse(cl);
});
