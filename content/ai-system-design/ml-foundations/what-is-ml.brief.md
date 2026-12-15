### What this is about
You want to catch spam using one number: how many links an email has. Someone guesses a rule such as "more than 8 links is spam". Machine learning means letting labelled examples choose that number. This lab does the smallest possible version of that, and then asks when a model is good enough to ship.

### What you need to know
- **Training** examples are used to choose the rule; **test** examples, kept aside, check it.
- **Accuracy** is the share of predictions that match the labels: `(predictions == labels).mean()`.
- A **baseline** is the dumb alternative, such as always predicting the commonest answer. A model must beat it.

### What you'll do
Run the first cell. It makes 400 fake emails (`x` is the link count, `y` is 1 for spam) and shows how well the guessed rule does. Then do the two tasks.

## Task 1
Write `fit(x, y)`. `x` and `y` are NumPy arrays: link counts and 0/1 labels.

**Return** the whole number `t` from 0 to 10 for which the rule "spam if `x > t`" is right most often on those examples. Try all eleven and keep the best.

**Check expects** your threshold, learned on the training set, to score above 0.8 on the test set.

## Task 2
A model that says "not spam" every time is 95% accurate if only 5% of mail is spam. Write `should_ship(labels, model_preds, rule_preds, margin=0.02)`. The three arguments are lists of the same length.

**Return** `True` only if the model's accuracy is at least `margin` higher than **both**:
- the accuracy of the hand-written rule's predictions, and
- the accuracy of always predicting the commonest label.

Empty input returns `False`.
