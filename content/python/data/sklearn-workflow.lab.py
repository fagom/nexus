# %% [lab] 35 | An honest model
# %%
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.dummy import DummyClassifier

X, y = make_classification(n_samples=600, n_features=10, weights=[0.9], random_state=0)
X_train, X_test, y_train, y_test = train_test_split(X, y, stratify=y, random_state=0)
DummyClassifier().fit(X_train, y_train).score(X_test, y_test), y.mean()
# %% [task] Beat the baseline properly
# Write `build()` returning an **unfitted** pipeline that scales the features and fits a logistic
# regression with balanced class weights.
# %% [starter]
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

def build():
    return DummyClassifier()
# %% [solution]
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

def build():
    return make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced"))
# %% [check]
from sklearn.metrics import recall_score
model = build()
assert hasattr(model, "steps"), "Return a pipeline"
names = [s[1].__class__.__name__ for s in model.steps]
assert names == ["StandardScaler", "LogisticRegression"], names
pred = model.fit(X_train, y_train).predict(X_test)
assert recall_score(y_test, pred) > 0.6, "Balanced class weights should catch most of the rare class"
