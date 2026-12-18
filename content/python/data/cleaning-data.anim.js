anim("Cleaning data", (a) => {
  const raw = a.grid(180, 150, [["Asha", "42", "2026-01-03"], ["asha ", "NaN", "03/01/26"], ["Ravi", "x7", ""]], { w: 190, h: 56, color: "rose" });
  const note = a.text(640, 440, "", { size: 30, mono: true, weight: 700 });
  a.say("Real data arrives messy. First **inspect**: count the gaps before touching anything.");
  raw.flat().forEach((c) => a.show(c, { dur: 0.15 }));
  a.show(note); a.set(note, "isna().sum() → age: 1, date: 1", { color: "err" });
  a.say("**Convert** bad values on purpose: `to_numeric(errors='coerce')` turns junk into NaN, not a crash.");
  a.paint([raw[1][1], raw[2][1]], "orange"); a.set(raw[2][1], "NaN");
  a.say("Fix text first: strip spaces and lower-case, so 'asha ' and 'Asha' become one value.");
  a.set(raw[1][0], "asha"); a.set(raw[0][0], "asha"); a.paint([raw[0][0], raw[1][0]], "teal");
  a.say("**Dedupe** by identity, not by whole-row equality. Decide which row wins.");
  a.dim(raw[1]); a.paint(raw[0], "green"); a.set(note, "drop_duplicates(subset='name')", { color: "res" });
  a.say("Record what you removed. Silent cleaning hides bugs.");
});
