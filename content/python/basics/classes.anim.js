anim("Classes and dataclasses", (a) => {
  const cls = a.box(240, 190, { label: "class Order", sub: "id, item, qty", color: "violet", w: 300, h: 120 });
  const o1 = a.box(760, 150, { label: "Order(1, tea, 2)", color: "blue", w: 300 });
  const o2 = a.box(760, 270, { label: "Order(2, dosa, 1)", color: "blue", w: 300 });
  const eq = a.text(1000, 390, "", { size: 30, mono: true, weight: 700 });
  a.say("A **class** is a blueprint: it says which fields an object has and what it can do.");
  a.show(cls);
  a.say("Each call creates a separate **object** with its own values.");
  a.show([o1, o2]); a.show([a.link(cls, o1), a.link(cls, o2)]);
  a.say("A `@dataclass` writes `__init__`, `__repr__` and `__eq__` for you from the field list.");
  a.pulse(cls); a.set(cls, "@dataclass");
  a.say("Two objects with the same field values are **equal**, though they are different objects.");
  a.show(eq); a.set(eq, "Order(1,tea,2) == Order(1,tea,2)", { color: "res" });
  a.say("Methods add behaviour, and a `@property` looks like a field but is computed.");
  a.paint(o1, "green"); a.pulse(o1);
  a.say("A **protocol** describes the methods you need, so any object with them fits: duck typing, checked by types.");
  a.paint([o1, o2], "teal");
});
