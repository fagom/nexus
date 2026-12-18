anim("The scikit-learn workflow", (a) => {
  const data = a.box(150, 170, { label: "data", shape: "db", color: "slate", w: 150, h: 110 });
  const train = a.box(470, 120, { label: "train 80%", color: "blue", w: 200 });
  const test = a.box(470, 250, { label: "test 20%", color: "orange", w: 200 });
  const pipe = a.box(830, 120, { label: "Pipeline", sub: "scale → model", color: "violet", w: 250, h: 110 });
  const score = a.box(830, 330, { label: "score on test", color: "green", w: 250 });
  const cv = a.box(470, 440, { label: "5-fold CV", sub: "5 scores, mean ± spread", color: "teal", w: 300, h: 100 });
  a.say("Split first. The **test set** is locked away until the end.");
  a.show([data, train, test]); a.show([a.link(data, train), a.link(data, test)]);
  a.say("A **Pipeline** chains preprocessing and the model, so both are fitted on train data only.");
  a.show(pipe); a.show(a.link(train, pipe, { label: "fit" }));
  a.say("Evaluate once on the test set. Accuracy alone can mislead on imbalanced classes.");
  a.show(score); a.show(a.link(test, score)); a.show(a.link(pipe, score)); a.pulse(score);
  a.say("**Cross-validation** repeats the split to see how stable the score is.");
  a.show(cv); a.pulse(cv);
  a.say("Tune on validation folds, and touch the test set only for the final number.");
});
