anim("Sliding window: longest substring without repeats", (a) => {
  const s = ["a", "b", "c", "a", "b", "d", "c", "b"];
  const x = (i) => 290 + i * 100;
  const cells = a.cells(290, 250, s, { w: 88, h: 88, gap: 12, size: 34, index: true });
  const frame = [0, 1, 2, 3, 4, 5, 6, 7].map((n) => a.zone(0, 250, (n + 1) * 100 - 4, 108, "", { color: "blue" }));
  const left = a.text(x(0), 150, "left ↓", { size: 26, color: "ping", weight: 700 });
  const right = a.text(x(0), 390, "↑ right", { size: 26, color: "res", weight: 700 });
  const bestLabel = a.text(520, 480, "best length:", { size: 30, color: "muted" });
  const bests = [0, 1, 2, 3, 4].map((n) => a.text(660, 480, String(n), { size: 40, weight: 800, color: "res" }));

  a.say("Find the longest stretch with **no repeated letter**. Checking every substring would cost O(n²) or worse.");
  a.show(cells);
  a.say("Keep a window between two pointers. **right** takes letters in; **left** gives them up.");
  a.all(() => a.show([left, right, bestLabel, bests[0]]));

  let l = 0, best = 0, shown = null;
  const windowAt = (from, to) => {
    const len = to - from + 1;
    const next = frame[len - 1];
    const cx = (x(from) + x(to)) / 2;
    a.all(() => {
      a.move(next, cx, 250, { dur: 0.35 });
      if (shown && shown !== next) a.hide(shown, { dur: 0.35 });
      a.show(next, { dur: 0.35 });
    });
    shown = next;
  };
  const captions = {
    0: "Move right one letter at a time. While every letter is new, the window just grows.",
    3: "The next **a** is already inside. Move left past the old a, then carry on.",
    5: "**d** is new, so the window grows again, to 4.",
    6: "Another repeat: **c**. left jumps just past the old c.",
    7: "And **b** repeats. Each pointer only ever moves forward, so the whole scan is **O(n)**.",
  };
  const last = {};
  s.forEach((ch, r) => {
    if (captions[r]) a.say(captions[r]);
    a.move(right, x(r), 390, { dur: 0.4 });
    if (last[ch] !== undefined && last[ch] >= l) {
      a.paint([cells[last[ch]], cells[r]], "rose");
      a.pulse([cells[last[ch]], cells[r]]);
      l = last[ch] + 1;
      a.move(left, x(l), 150, { dur: 0.6 });
      a.paint([cells[last[ch]], cells[r]], "card");
    }
    last[ch] = r;
    windowAt(l, r);
    const len = r - l + 1;
    if (len > best) {
      a.all(() => { a.hide(bests[best], { dur: 0.2 }); a.show(bests[len], { dur: 0.3 }); });
      best = len;
    }
    a.wait(0.5);
  });
  a.say("Answer: **4**. Remember the pattern: grow on the right, shrink from the left until the window is valid again.");
  a.paint([cells[2], cells[3], cells[4], cells[5]], "green");
});
