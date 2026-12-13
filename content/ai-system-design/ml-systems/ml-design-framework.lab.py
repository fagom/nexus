# %% [lab] 30 | From product goal to model and baseline
# %%
import numpy as np, pandas as pd

rng = np.random.default_rng(0)
n = 3000
df = pd.DataFrame({"past_orders": rng.poisson(3, n), "days_since": rng.integers(0, 90, n)})
logit = 0.5 * df.past_orders - 0.05 * df.days_since
df["bought"] = (rng.random(n) < 1 / (1 + np.exp(-logit))).astype(int)
df.head()
# %% [task] Beat the simple rule
# Write `baseline(train, test)` returning accuracy of always predicting the majority class of `train`, and
# `model(train, test)` returning the accuracy of a logistic regression on the two features.
# %% [starter]
def baseline(train, test):
    return 0.0

def model(train, test):
    return 0.0
# %% [solution]
from sklearn.linear_model import LogisticRegression

def baseline(train, test):
    return float((test.bought == train.bought.mode()[0]).mean())

def model(train, test):
    cols = ["past_orders", "days_since"]
    return float(LogisticRegression().fit(train[cols], train.bought).score(test[cols], test.bought))
# %% [check]
tr, te = df.iloc[:2000], df.iloc[2000:]
assert abs(baseline(tr, te) - (te.bought == tr.bought.mode()[0]).mean()) < 1e-9
assert model(tr, te) > baseline(tr, te) + 0.1
