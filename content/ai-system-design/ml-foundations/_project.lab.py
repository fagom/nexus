# %% [lab] 45 | Project: a spam filter end to end
# Build, evaluate and tune a small classifier the way you would describe it in an interview.
# %%
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
import numpy as np

X, y = make_classification(n_samples=3000, n_features=20, n_informative=6, weights=[0.93], random_state=0)
X_train, X_temp, y_train, y_temp = train_test_split(X, y, test_size=0.4, stratify=y, random_state=0)
X_val, X_test, y_val, y_test = train_test_split(X_temp, y_temp, test_size=0.5, stratify=y_temp, random_state=0)
len(y_train), len(y_val), len(y_test), y.mean().round(3)
# %% [task] Train a pipeline
# Define `model`: a fitted scikit-learn pipeline (scaling, then logistic regression with balanced class
# weights) trained on the training split only.
# %% [starter]
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

model = None
# %% [solution]
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

model = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced")).fit(X_train, y_train)
# %% [check]
assert model is not None and hasattr(model, "predict_proba"), "Fit a pipeline"
assert int(model[0].n_samples_seen_) == len(y_train), "Fit on the training split only"
# %% [task] Choose a threshold on validation data
# The product needs precision of at least 0.6. Set `threshold` to the value giving the highest recall
# on the **validation** split while keeping that precision.
# %% [starter]
threshold = 0.5
# %% [solution]
from sklearn.metrics import precision_recall_curve

p, r, t = precision_recall_curve(y_val, model.predict_proba(X_val)[:, 1])
ok = p[:-1] >= 0.6
threshold = float(t[ok][np.argmax(r[:-1][ok])])
# %% [check]
s = model.predict_proba(X_val)[:, 1]
pred = s >= threshold
assert pred.any() and y_val[pred].mean() >= 0.6 - 1e-9, "Precision on validation must be at least 0.6"
for t in np.unique(s):
    q = s >= t
    if y_val[q].mean() >= 0.6:
        assert y_val[pred].sum() >= y_val[q].sum(), "Another threshold catches more at the same precision"
# %% [task] Report on the test set, once
# Define `report = {"precision": ..., "recall": ...}` for your model and threshold on the test split.
# %% [starter]
report = {}
# %% [solution]
pred = model.predict_proba(X_test)[:, 1] >= threshold
report = {"precision": float(y_test[pred].mean()), "recall": float(pred[y_test == 1].mean())}
# %% [check]
q = model.predict_proba(X_test)[:, 1] >= threshold
assert abs(report["precision"] - y_test[q].mean()) < 1e-9 and abs(report["recall"] - q[y_test == 1].mean()) < 1e-9
