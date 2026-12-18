anim("Decorators", (a) => {
  const call = a.box(150, 200, { label: "total(3)", color: "blue", w: 180 });
  const wrap = a.box(520, 200, { label: "wrapper", sub: "before / after", color: "violet", w: 250, h: 120 });
  const fn = a.box(880, 200, { label: "total", sub: "the original", color: "slate", w: 220, h: 100 });
  const arg = a.box(520, 400, { label: "@retry(times=3)", sub: "a factory returns the decorator", color: "orange", w: 360, h: 100 });
  const cm = a.box(1000, 430, { label: "with timer():", sub: "enter … exit", color: "teal", w: 300, h: 100 });
  a.say("`@log` above a function means `total = log(total)`. The name now points at a **wrapper**.");
  a.show([call, wrap, fn]); a.show([a.link(call, wrap), a.link(wrap, fn)]);
  a.say("The wrapper runs code **before**, calls the original, then runs code **after**.");
  a.send(call, wrap); a.pulse(wrap); a.send(wrap, fn); a.send(fn, wrap, { color: "res" });
  a.say("Use `functools.wraps`, or the function loses its name and docstring.");
  a.pulse(wrap);
  a.say("A decorator **with arguments** is a function that returns the decorator.");
  a.show(arg); a.show(a.link(arg, wrap, { dashed: true }));
  a.say("A **context manager** guarantees cleanup around a block, even if it raises.");
  a.show(cm); a.pulse(cm);
});
