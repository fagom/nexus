anim("NumPy arrays", (a) => {
  const arr = a.cells(250, 150, ["3", "8", "1", "9", "4", "7"], { color: "blue", index: true });
  const mask = a.cells(250, 300, ["F", "T", "F", "T", "F", "T"], { color: "slate" });
  const pick = a.box(640, 470, { label: "arr[arr > 5] → [8, 9, 7]", color: "green", w: 460 });
  const shape = a.text(1010, 150, "", { size: 30, mono: true, weight: 700 });
  a.say("An **array** holds one type, in a fixed shape. That is what makes it fast.");
  a.show(arr); a.show(shape); a.set(shape, "shape (6,)  int64", { color: "res" });
  a.say("**Slicing** takes a range, and the result is a **view** of the same memory.");
  a.paint([arr[1], arr[2], arr[3]], "violet"); a.pulse([arr[1], arr[2], arr[3]]);
  a.say("A **boolean mask** keeps only the positions where a test is true.");
  a.paint([arr[1], arr[2], arr[3]], "blue"); a.show(mask); a.paint([mask[1], mask[3], mask[5]], "green");
  a.show(pick); a.paint([arr[1], arr[3], arr[5]], "green");
  a.say("**Vectorise**: `arr * 2` runs one loop in compiled code, not a Python loop per item.");
  a.pulse(arr); a.set(shape, "arr * 2  → 6 values at once", { color: "res" });
});
