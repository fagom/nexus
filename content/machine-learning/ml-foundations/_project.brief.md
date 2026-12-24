### What this is about
The whole journey of a small classifier, as you would describe it in an interview: train it, choose its threshold from a product requirement, report honestly, then take costs into account.

### What you need to know
- Three splits: **train** to fit, **validation** to choose settings, **test** to report once at the end.
- A scikit-learn **pipeline** chains steps: `make_pipeline(StandardScaler(), LogisticRegression(...)).fit(X, y)`.
- `class_weight="balanced"` stops the rare class being ignored.
- `model.predict_proba(X)[:, 1]` is the probability of the positive class (spam).

### What you'll do
Run the first cell: 3,000 examples, about 7% positive, already split. Work through the tasks in order, since each uses the one before.

## Task 1
Create `model`: a pipeline of `StandardScaler` then `LogisticRegression` with balanced class weights, fitted on `X_train` and `y_train` **only**.

**Check expects** a fitted pipeline that saw exactly the training rows.

## Task 2
The product requires **precision of at least 0.6**. Set `threshold` to the value that catches the most spam (highest recall) on the **validation** split while keeping that precision.

`sklearn.metrics.precision_recall_curve` gives precision and recall for every threshold.

## Task 3
Now use the test split, once. Set `report = {"precision": ..., "recall": ...}` for your model and threshold on `X_test`, `y_test`. Do not change the threshold after seeing these numbers.

## Task 4
Mistakes have different prices: hiding a real email is not the same as letting spam through. Write `best_threshold(labels, scores, fp_cost, fn_cost)`.

- A **false positive** (flagged, but not spam) costs `fp_cost`; a **false negative** (missed spam) costs `fn_cost`.
- Spam is predicted when `score >= threshold`.
- Try every distinct score, and also infinity (flag nothing).

**Return** the threshold with the lowest total cost; if two tie, the higher one.
