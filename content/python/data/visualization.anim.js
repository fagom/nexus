anim("Plotting with Matplotlib", (a) => {
  const fig = a.zone(430, 270, 560, 360, "Figure", { color: "slate" });
  const ax = a.box(430, 290, { label: "Axes", sub: "x, y, ticks", color: "card", w: 440, h: 230 });
  const bars = [a.bar(300, 340, 80, { color: "blue", value: 1, h: 26 }), a.bar(300, 376, 140, { color: "orange", value: 1, h: 26 })];
  const lab = a.box(960, 190, { label: "title, labels, legend", color: "violet", w: 340 });
  const sav = a.box(960, 330, { label: "savefig / show", color: "green", w: 340 });
  a.say("A **Figure** is the canvas. **Axes** are one plot inside it, with its own scales.");
  a.show(fig); a.show(ax);
  a.say("Draw with one call per series: `plot`, `bar`, `hist`, `scatter`.");
  a.show(bars);
  a.say("Pick the chart for the question: a line for change, bars for comparing, a histogram for spread.");
  a.pulse(bars);
  a.say("**Explain** it: title, axis labels with units, and a legend only when several series share the axes.");
  a.show(lab); a.show(a.link(ax, lab));
  a.say("Then save or show it. Same code, same picture, every time.");
  a.show(sav); a.show(a.link(lab, sav));
});
