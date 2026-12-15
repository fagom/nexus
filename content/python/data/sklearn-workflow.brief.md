### What this is about
A model that "scores 90%" may be doing nothing on data where 90% is one class. You build a proper pipeline, then split data so the same person is never in both training and test.

### What you need to know
- A **dummy** classifier is the baseline to beat.
- A **pipeline** keeps scaling inside training, so test data cannot leak into it.
- `class_weight="balanced"` weighs the rare class up.
- Rows from one user are alike: split by **user**, not by row.

### What you'll do
Run the first cell to see the baseline's flattering score. Then do both tasks.

## Task 1
Write `build()` returning an **unfitted** `make_pipeline(StandardScaler(), LogisticRegression(...))` with balanced class weights.

**Check expects** it to find over 60% of the rare class.

## Task 2
Write `split_by_user(users, test_fraction=0.25)`, where `users[i]` owns row `i`.

**Return** `(train_indices, test_indices)` in row order, with each user entirely on one side, decided by a `hashlib` hash of the user so it is the same every run and in any order.
