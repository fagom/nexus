# %% [lab] 55 | Project: a churn model, end to end
# %%
import numpy as np, pandas as pd

rng = np.random.default_rng(0)
n = 4000
data = pd.DataFrame({"week": rng.integers(1, 21, n), "logins": rng.poisson(5, n), "tickets": rng.poisson(1, n)})
p = 1 / (1 + np.exp(-(1.5 * data.tickets - 0.9 * data.logins + 2)))
data["churn"] = (rng.random(n) < p).astype(int)
data.groupby("churn")[["logins", "tickets"]].mean().round(2)
# %% [task] Split by time
# Write `split(data)` returning weeks 1–14 as train and 15–20 as test.
# %% [starter]
def split(data):
    return data.sample(frac=0.7, random_state=0), data.sample(frac=0.3, random_state=1)
# %% [solution]
def split(data):
    return data[data.week <= 14], data[data.week > 14]
# %% [check]
tr, te = split(data)
assert tr.week.max() == 14 and te.week.min() == 15 and len(tr) + len(te) == len(data), "Test on the future only"
# %% [task] Train and evaluate
# Write `train(frame)` returning a fitted classifier on `logins` and `tickets`, and `auc(model, frame)`.
# %% [starter]
def train(frame):
    return None

def auc(model, frame):
    return 0.5
# %% [solution]
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

FEATURES = ["logins", "tickets"]

def train(frame):
    return LogisticRegression().fit(frame[FEATURES], frame.churn)

def auc(model, frame):
    return float(roc_auc_score(frame.churn, model.predict_proba(frame[FEATURES])[:, 1]))
# %% [check]
tr, te = split(data)
assert auc(train(tr), te) > 0.85
# %% [task] Monitor in production
# Write `check(model, frame, baseline_rate)` returning `"retrain"` if the mean predicted churn differs from
# `baseline_rate` by more than 0.1, else `"ok"`.
# %% [starter]
def check(model, frame, baseline_rate):
    return "ok"
# %% [solution]
def check(model, frame, baseline_rate):
    return "retrain" if abs(model.predict_proba(frame[FEATURES])[:, 1].mean() - baseline_rate) > 0.1 else "ok"
# %% [check]
tr, te = split(data)
m = train(tr)
assert check(m, te, tr.churn.mean()) == "ok"
assert check(m, te.assign(logins=0), tr.churn.mean()) == "retrain", "A broken login feed should be noticed"
