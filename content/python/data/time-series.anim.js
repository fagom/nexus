anim("Time series", (a) => {
  const days = a.cells(150, 150, ["1", "2", "3", "4", "5", "6", "7"], { color: "blue", w: 80, index: true });
  const vals = a.cells(150, 240, ["10", "12", "9", "14", "15", "11", "16"], { color: "card", w: 80 });
  const week = a.box(1020, 150, { label: "resample('W')", sub: "mean: 12.4", color: "green", w: 260, h: 100 });
  const roll = a.box(430, 430, { label: "rolling(3).mean()", sub: "uses past values only", color: "violet", w: 340, h: 100 });
  a.say("A **datetime index** makes time the label: slice by date and align automatically.");
  a.show(days); a.show(vals);
  a.say("**Resample** changes frequency: days into weeks, weeks into months, with an aggregate.");
  a.show(week); a.paint(vals, "teal"); a.show(a.link(vals[6], week));
  a.say("A **rolling window** looks back over the last n points. The first n-1 are NaN.");
  a.show(roll); a.paint([vals[2], vals[3], vals[4]], "violet"); a.pulse([vals[2], vals[3], vals[4]]);
  a.say("`shift` moves values in time, for lags and changes. Never let a feature see the **future**.");
  a.paint(vals, "card"); a.move(roll, 430, 430); a.pulse(roll);
  a.say("Split train and test **by time**, never at random.");
});
