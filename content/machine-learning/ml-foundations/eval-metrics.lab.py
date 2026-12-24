# %% [lab] 30 | Precision, recall and the threshold
# %%
import numpy as np

rng = np.random.default_rng(1)
y = (rng.random(2000) < 0.05).astype(int)
score = np.clip(rng.normal(0.2 + 0.45 * y, 0.15), 0, 1)
print("positive rate", y.mean(), " accuracy of always 'no'", 1 - y.mean())
# %% [task] Metrics at a threshold
# Write `precision_recall(y, score, t)` for predicting positive when `score >= t` (precision is 1.0 when
# nothing is predicted positive), and `threshold_for_recall(y, score, target)` returning the **highest**
# threshold among the scores that still reaches the target recall.
# %% [starter]
def precision_recall(y, score, t):
    return 0.0, 0.0

def threshold_for_recall(y, score, target):
    return 0.5
# %% [solution]
def precision_recall(y, score, t):
    pred = score >= t
    tp = int((pred & (y == 1)).sum())
    return (tp / pred.sum() if pred.any() else 1.0), tp / (y == 1).sum()

def threshold_for_recall(y, score, target):
    positives = np.sort(score[y == 1])[::-1]
    return float(positives[int(np.ceil(target * len(positives))) - 1])
# %% [check]
yy, ss = np.array([1, 0, 1, 0, 1]), np.array([0.9, 0.8, 0.7, 0.2, 0.1])
assert np.allclose(precision_recall(yy, ss, 0.75), (0.5, 1 / 3))
assert precision_recall(yy, ss, 2.0) == (1.0, 0.0)
assert abs(threshold_for_recall(yy, ss, 0.6) - 0.7) < 1e-9
t = threshold_for_recall(y, score, 0.9)
assert precision_recall(y, score, t)[1] >= 0.9 and precision_recall(y, score, t + 1e-6)[1] < 0.9
