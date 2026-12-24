### What this is about
Churn prediction from split to production: test on the future, measure ranking quality, watch for a broken data feed and keep serving when the model fails.

### What you need to know
- **Split by time**: training on later weeks and testing on earlier ones cheats.
- **AUC** is the chance a random churner is scored above a random stayer; 0.5 is guessing.
- A sudden change in the average prediction often means a broken input.
- A **fallback** value keeps the product working when the model cannot.

### What you'll do
Run the first cell for 4,000 customer weeks. Do tasks 1 to 3 in order; task 4 stands alone.

## Task 1
Write `split(data)` returning `(train, test)`: weeks 1 to 14 and weeks 15 to 20.

## Task 2
Write `train(frame)`: fit a classifier that has `predict_proba` on the columns `logins` and `tickets`, predicting `churn`.

Write `auc(model, frame)` using `roc_auc_score`. **Check expects** above 0.85 on the test weeks.

## Task 3
Write `check(model, frame, baseline_rate)`: `"retrain"` if the mean predicted churn differs from `baseline_rate` by more than 0.1, else `"ok"`.

**Check expects** `"retrain"` when the login feed breaks and reads zero.

## Task 4
Write `score(user, model, defaults, log)`.
- Return `model(user)` if it is between 0 and 1.
- If the model raises, append `"error"` to `log`; if the value is out of range or `NaN`, append `"invalid"`.
- In both cases return `defaults[user["segment"]]`, or `defaults["other"]` if there is no entry.
