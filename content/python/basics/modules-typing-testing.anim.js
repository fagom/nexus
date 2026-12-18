anim("Modules, types and tests", (a) => {
  const m1 = a.box(190, 170, { label: "billing.py", color: "blue", w: 230 });
  const m2 = a.box(190, 310, { label: "main.py", color: "blue", w: 230 });
  const imp = a.link(m2, m1, { label: "import" });
  const ty = a.box(620, 170, { label: "def total(xs: list[int]) -> int", color: "violet", w: 560, h: 76, size: 22 });
  const chk = a.box(940, 310, { label: "type checker", color: "orange", w: 230 });
  const tst = a.box(620, 440, { label: "def test_total(): assert total([1,2]) == 3", color: "teal", w: 640, h: 76, size: 21 });
  const ok = a.text(1060, 440, "", { size: 34, mono: true, weight: 700 });
  a.say("Each file is a **module**: its own namespace. `import` brings names from another.");
  a.show([m1, m2]); a.show(imp);
  a.say("**Type hints** record what goes in and out. Python ignores them at run time.");
  a.show(ty);
  a.say("A checker such as `mypy` reads them and finds mismatches **before** you run.");
  a.show(chk); a.show(a.link(ty, chk)); a.pulse(chk);
  a.say("A **test** is an example that runs. `assert` fails loudly when it is wrong.");
  a.show(tst); a.show(ok); a.set(ok, "1 passed", { color: "res" });
  a.say("Together they make change safe: types catch shape errors, tests catch wrong answers.");
  a.pulse([ty, tst]);
});
