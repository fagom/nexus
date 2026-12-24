### What this is about
When only 5% of cases are positive (fraud, disease), accuracy is useless: saying "no" every time scores 95%. You measure what matters instead, and pick the score at which to act.

### What you need to know
- A model gives each case a **score**; you predict positive when `score >= t`, the **threshold**.
- **Precision**: of those you flagged, how many were really positive.
- **Recall**: of the real positives, how many you flagged.
- Lowering the threshold raises recall and usually lowers precision.
- NumPy masks help: `((score >= t) & (y == 1)).sum()` counts true positives.

### What you'll do
Run the first cell to create 2,000 labelled scores, then do both tasks.

## Task 1
Write two functions.

`precision_recall(y, score, t)` returns `(precision, recall)`. If nothing is flagged, precision is 1.0.

`threshold_for_recall(y, score, target)` returns the **highest** threshold, taken from the scores themselves, whose recall is still at least `target`.

**Hint of the idea:** sort the positives' scores from high to low and see how far down you must go to include that share of them.

## Task 2
A single average can hide a group that is served badly. Write `report(labels, preds, groups)`: three lists of the same length, with 0/1 labels, 0/1 predictions and a group name per row.

**Return** a dictionary `{group: (precision, recall, n)}`, where `n` is the number of rows in the group. Where a value cannot be computed (nothing predicted positive, or no real positives), use `None`, not 0.

Raise `ValueError` if the list lengths differ.
