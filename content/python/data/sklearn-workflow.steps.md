## 1
### Split: train and test

Think of a **student preparing for an exam**. If the teacher sets the exam from exactly the practice questions the student studied, a high score proves only that the student memorised the answers, not that they understood the subject. A fair test uses **questions the student has never seen**. Machine learning has the same problem: a model can score brilliantly on the data it learned from and then fail on new data, an effect called **overfitting**. The remedy is simple and absolutely fundamental: hold back part of the data, never touch it while learning, and use it only at the end as the "real exam".

The caption: *"`train_test_split(X, y, stratify=y, random_state=0)`"*. The picture shows one box: `data`.

### What scikit-learn is

**scikit-learn** (`sklearn`) is Python's standard library for classical machine learning: classification, regression, clustering, preprocessing, model selection and metrics. Its great strength is a **consistent interface**: every model, whatever the algorithm, is used the same way, which is what lets you swap one for another in one line.

| Method | Meaning |
|---|---|
| `model.fit(X, y)` | Learn from features `X` and known answers `y` |
| `model.predict(X)` | Produce predictions for new rows |
| `model.predict_proba(X)` | Predicted probabilities (classifiers) |
| `model.score(X, y)` | A default quality number (accuracy for classifiers) |
| `transformer.fit(X)` then `.transform(X)` | Learn a rule (e.g., column means), then apply it |

Conventional names: **`X`** is the feature table (rows = examples, columns = measurements, shape `(n_samples, n_features)`), and **`y`** is the **target**, the thing to predict (one value per row).

### A dataset to work with

Our worked example uses a generated binary-classification dataset, so every number below can be reproduced. It has 400 rows and 6 numeric features, with about 20% positives (the rare class we care about, like fraud or churn):

```python
from sklearn.datasets import make_classification

X, y = make_classification(
    n_samples=400, n_features=6, n_informative=3,
    weights=[0.8, 0.2], class_sep=2.0, random_state=0,
)
print(X.shape, y.mean())          # (400, 6) 0.205
```

`y.mean()` is 0.205: 20.5% of the rows are the positive class. (`class_sep=2.0` makes the classes reasonably separable so the model has something to learn; `random_state` makes the generated data repeatable.)

### Splitting

```python
from sklearn.model_selection import train_test_split

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.25, stratify=y, random_state=0,
)
print(X_train.shape, X_test.shape)                     # (300, 6) (100, 6)
print(y.mean(), y_train.mean().round(3), y_test.mean())   # 0.205 0.203 0.21
```

Four decisions in one call:

| Argument | Why |
|---|---|
| `test_size=0.25` | Hold back 25% of rows (100) for the final exam; 300 remain for learning. Typical test shares are 10–30%; small data needs a bigger share for a trustworthy test |
| **`stratify=y`** | Keep the **class proportions** the same in both parts. Our train set is 20.3% positive and our test set 21%, close to the overall 20.5%. Without stratification, a rare class can end up under- or over-represented by chance (one unlucky split gave a test share of 22% on this data) |
| **`random_state=0`** | Fixes the shuffle so you get the same split every run: essential for reproducible experiments and debugging |
| (default `shuffle=True`) | Mixes the rows before splitting. **Turn it off for time series** (split by time instead, see the time-series lesson) |

The `X_train`/`y_train` pair is for fitting and tuning. The `X_test`/`y_test` pair is the sealed envelope: **look at it once, at the end**. If you keep peeking at test scores and adjusting the model until they look good, the test set quietly becomes part of training and the score becomes optimistic.

### The baseline: what does "no skill" score?

Before judging any model, find what a trivial one scores:

```python
from sklearn.dummy import DummyClassifier

dummy = DummyClassifier(strategy="most_frequent").fit(X_train, y_train)
print(dummy.score(X_test, y_test))            # 0.79
```

A model that **always predicts the majority class** ("not positive") is right 79% of the time on this test set, because 79 of 100 rows are negative. **Any real model must beat this.** It also previews the warning of step 3: with imbalanced classes, "accuracy" can look decent while the model is useless for the class you care about.

### Three kinds of data split you'll meet

| Split | Used for |
|---|---|
| **Train** | Fitting the model's parameters |
| **Validation** (or cross-validation folds) | Choosing between models and tuning settings |
| **Test** | One final, honest estimate of performance on unseen data |

For small datasets, rather than carving out a validation set, we use **cross-validation** (step 3), which reuses the training data cleverly.

### Reading the diagram

One box: `data`. **All the work starts from the full dataset; the very next thing to do, before cleaning with statistics or fitting anything, is to separate a test portion that nothing will learn from.** Say what `stratify=y` protects and why `random_state` matters.

### What an interviewer will push on

*"Why split into train and test?"* "To estimate how the model will do on data it hasn't seen; a model evaluated on its own training data looks better than it is because it can memorise, so I fit on the train portion and report once on a held-out test portion that was never used for any decision."

*"What does `stratify` do?"* "It preserves the class proportions in both splits, which matters for imbalanced targets, otherwise a rare class could be under-represented in the test set by chance and make the evaluation noisy or meaningless."

> **New words**
> - **scikit-learn:** Python's standard classical-ML library.
> - **Features (`X`) / target (`y`):** the inputs / the thing to predict.
> - **Overfitting:** fitting noise and failing on new data.
> - **Train / test split:** learning data versus a held-back exam.
> - **Stratification:** keeping class proportions in each split.
> - **Baseline (dummy) model:** a trivial predictor to beat.
> - **Reproducibility (`random_state`):** the same result every run.
> - **Class imbalance:** one class far rarer than another.

### Check yourself

**1. With 400 rows and `test_size=0.25`, how many rows train the model?**
300.

**2. What does a "most frequent class" baseline score if 79% of the test rows are negative?**
0.79 accuracy.

## 2
### Pipeline: steps as one estimator

The caption: *"`make_pipeline(StandardScaler(), LogisticRegression())`"*. The picture adds `split` and `pipeline`: `data → split → pipeline`.

### Preprocessing has to be learned, too

Most models want features on comparable scales: a column in the thousands (salary in ₹) would drown out one between 0 and 1 (a ratio). **Standardising** rescales each column to mean 0 and spread 1, using the column's mean and standard deviation (the NumPy lesson's z-score). Notice the key fact: **those means and standard deviations are learned from data**. That raises the question: *learned from which data?*

### The leakage trap

The tempting shortcut:

```python
scaler = StandardScaler().fit(X)            # ✗ mean/std computed on ALL rows, test rows included
X_scaled = scaler.transform(X)
X_train, X_test, ... = train_test_split(X_scaled, y, ...)
```

The test rows influenced the scaling numbers, so information about the "unseen" exam leaked into the preparation. On our data the first feature's mean is -0.04 when computed on all rows versus -0.04 on the training rows only (a tiny difference), and the second feature's is 0.04 versus 0.07. The effect looks small here, but with imputation, feature selection, target encoding or text vocabularies, **leakage can make a model look dramatically better than it is**, then fail in production. The rule:

> **Every learned step (scaling, imputing, encoding, feature selection) must be fitted on the training data only, then applied (not re-fitted) to the test data.**

Doing this by hand is error-prone, which is exactly what pipelines solve.

### A pipeline: preprocessing and model as one object

```python
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

pipe = make_pipeline(StandardScaler(), LogisticRegression())
pipe.fit(X_train, y_train)            # fits the scaler on train, transforms, then fits the model
pred = pipe.predict(X_test)           # applies the TRAIN scaler to test, then predicts
```

`make_pipeline` chains steps: all but the last are **transformers** (`fit`/`transform`); the last is the **estimator** (`fit`/`predict`). Calling `fit` runs each step in order on the training data, **passing each step's output to the next**. Calling `predict` runs the same transformations (with the numbers learned on train) and then predicts. The whole pipeline is itself an estimator with `fit`, `predict` and `score`, so it can be cross-validated, tuned and saved as one unit. Benefits:

| Benefit | Why |
|---|---|
| **No leakage by construction** | Each step is fitted only on the data passed to `fit` (inside cross-validation, only the training folds) |
| **One object to deploy** | `joblib.dump(pipe, "model.joblib")`: the serving code can't forget the scaler |
| **Fewer bugs** | No chance of scaling test data with different numbers |
| **Easy swapping and tuning** | Change a step in one place; tune any step's settings |

Access steps by name: `pipe.named_steps.keys()` gives `['standardscaler', 'logisticregression']`, and `pipe[-1].coef_.shape` is `(1, 6)`, one learned weight per feature. The weights (for this run `[-0.09, 0.54, -0.31, -0.12, 0.59, 1.75]`) show which features push towards the positive class; because the features were standardised, their sizes are comparable, and feature 5 (weight 1.75) is the strongest signal.

### Real data: mixed columns with `ColumnTransformer`

Real tables mix numbers, categories and gaps, each needing different treatment. A **ColumnTransformer** applies different pipelines to different columns, then joins the results:

```python
import numpy as np, pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder

df = pd.DataFrame({
    "age":  [25, np.nan, 40, 35, 50, 29],
    "city": ["Pune", "Delhi", "Pune", "Delhi", "Pune", "Delhi"],
    "buy":  [0, 1, 0, 1, 1, 0],
})

prep = ColumnTransformer([
    ("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), ["age"]),
    ("cat", OneHotEncoder(handle_unknown="ignore"), ["city"]),
])
model = make_pipeline(prep, LogisticRegression())
model.fit(df[["age", "city"]], df["buy"])
print(prep.fit_transform(df[["age", "city"]]).shape)     # (6, 3)
```

What happens: the missing age is filled with the median (the cleaning lesson's choice, now learned only from training rows); ages are standardised; `city` is **one-hot encoded**: each city becomes its own 0/1 column (`city_Delhi`, `city_Pune`), because models can't use the text, and numbering cities 0, 1, 2 would wrongly imply an order. Total columns: 1 age + 2 city = **3**, hence the shape `(6, 3)`. `handle_unknown="ignore"` means a city never seen in training becomes all zeros instead of crashing in production.

The full workflow keeps the imputer, encoder, scaler and model together, so the *one* object you save already knows how to handle a raw row with a missing age and a new city.

### Choosing and trying models

Because every estimator shares `fit`/`predict`, swapping is trivial:

```python
from sklearn.ensemble import RandomForestClassifier
pipe = make_pipeline(StandardScaler(), RandomForestClassifier(random_state=0))
```

A sensible order of effort: **baseline** (dummy) → **simple linear model** (logistic or linear regression) → **tree ensemble** (random forest, gradient boosting) → anything fancier only if justified. Simple models are faster, explainable and often nearly as good on tabular data. Trees don't need scaling; linear models and distance-based models (k-nearest neighbours, SVMs) do. Keeping the scaler in the pipeline for all of them is harmless.

### What the learned model is

For logistic regression, `fit` finds the weights that best separate the classes on the training data; there is no magic, just an optimisation. Settings chosen *before* fitting (regularisation strength, tree depth, number of trees) are **hyperparameters**; the numbers found *by* fitting (weights, split points) are **parameters**. Tuning hyperparameters uses validation (the next step), never the test set. (Recent scikit-learn releases are renaming logistic regression's regularisation setting `C`; a deprecation message tells you the new spelling if you see it.)

### Reading the diagram

Three boxes: `data`, `split` and `pipeline`. **The split comes first and the pipeline is fitted only on the training side; the pipeline box contains every learned step, so the same preparation is applied identically, with training numbers, whenever new rows arrive.** Say what leaks if you fit the scaler on the full dataset before splitting.

### What an interviewer will push on

*"What is data leakage and how do pipelines prevent it?"* "Leakage is information from outside the training data, typically the test set, influencing training, such as fitting a scaler or imputer on all rows. A pipeline fits every step only on the data given to `fit`, and inside cross-validation only on the training folds, so the held-out rows never inform preprocessing."

*"How do you handle numeric and categorical columns together?"* "A `ColumnTransformer` that sends numeric columns through imputation and scaling and categorical columns through one-hot encoding with `handle_unknown='ignore'`, wrapped with the model in a single pipeline so the saved artefact accepts raw rows."

> **New words**
> - **Pipeline:** chained transformers plus a final estimator.
> - **Transformer / estimator:** `fit/transform` step / `fit/predict` model.
> - **Data leakage:** test information influencing training.
> - **`ColumnTransformer`:** different preprocessing per column group.
> - **One-hot encoding:** a 0/1 column per category.
> - **Imputer:** fills missing values.
> - **Hyperparameter / parameter:** chosen before / learned by fitting.
> - **`joblib`:** saves Python objects such as a fitted pipeline.

### Check yourself

**1. After one-hot encoding two cities and keeping one standardised age, how many columns result?**
3.

**2. Why is `handle_unknown="ignore"` useful in production?**
A category not seen in training doesn't crash prediction; it becomes all zeros.

## 3
### Validate: cross-validation

The caption: *"`cross_val_score` gives a spread, not one lucky number."* The picture's last box: `metrics`.

### Which number? Accuracy can lie

Our pipeline is fitted on the 300 training rows and predicts the 100 test rows. First instinct: check accuracy.

```python
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix

pipe = make_pipeline(StandardScaler(), LogisticRegression()).fit(X_train, y_train)
pred = pipe.predict(X_test)
print(accuracy_score(y_test, pred))         # 0.84
```

84% sounds good, but remember the baseline that always says "negative" scored **79%**. The gain is only five points. The confusion matrix shows what happened:

```python
print(confusion_matrix(y_test, pred).tolist())      # [[79, 0], [16, 5]]
```

Rows are the truth, columns the prediction (`[[true negatives, false positives], [false negatives, true positives]]`). So: all 79 negatives were called negative; of the **21 actual positives, only 5 were found and 16 were missed**. If positives are fraudulent transactions or patients with a disease, missing 16 of 21 is a failure that accuracy hid.

### The metrics, in plain words

| Metric | Formula | Question it answers | Our value |
|---|---|---|---|
| **Accuracy** | correct ÷ all | How often is it right overall? (misleading when one class dominates) | 0.84 |
| **Precision** | TP ÷ (TP + FP) | Of the cases I **flagged**, how many were truly positive? | 5 ÷ 5 = **1.0** |
| **Recall** (sensitivity) | TP ÷ (TP + FN) | Of the **real** positives, how many did I catch? | 5 ÷ 21 = **0.238** |
| **F1** | harmonic mean of precision and recall | A single number that punishes lopsided precision/recall | 0.385 |
| **ROC AUC** | area under the ROC curve | How well does the *score* rank positives above negatives, at any threshold? (0.5 = chance, 1.0 = perfect) | 0.834 |

Check them by hand with TP = 5, FP = 0, FN = 16, TN = 79: precision 5 ÷ (5 + 0) = 1.0; recall 5 ÷ (5 + 16) = 0.238; F1 = 2 × 1.0 × 0.238 ÷ (1.0 + 0.238) = 0.385 ✓. The model is *very cautious*: it flags only cases it is sure about (perfect precision) and misses most (poor recall).

**Which metric matters is a business decision.** Fraud screening that sends alerts to human reviewers wants high recall (catch most fraud) and tolerates some false alarms; a system that automatically blocks customers wants high precision. The trade-off is controlled by the **decision threshold**: classifiers produce a probability and `predict` uses 0.5; lowering it catches more positives (recall up) at the price of more false alarms (precision down). Tools: `predict_proba`, precision-recall curves, `class_weight="balanced"` to make rare-class errors cost more.

A deliberately weak example shows how serious imbalance can get. On a version of the data with a faint signal (the default `class_sep`), the same pipeline predicted **zero** positives: accuracy 0.79, identical to the dummy model, with recall 0. Switching to `LogisticRegression(class_weight="balanced")` made it flag many more cases: recall 0.81 and precision 0.37, but accuracy *fell* to 0.67. Accuracy went down while the model became more useful for finding positives: a perfect illustration of why you choose the metric before the model.

### One split is a noisy estimate

The 0.84 came from **one** particular 100-row test set containing 21 positives. A different random split would give a different number. Is the model really 84% accurate, or did we get a lucky split? And if we use that test set to compare five models, we're back to peeking. **Cross-validation** solves both.

### How k-fold cross-validation works

Divide the training data into *k* equal parts (**folds**), commonly 5. Run *k* rounds; each round, use one fold as a mini test set and the other *k − 1* folds to train:

```
Round 1:  [TEST][train][train][train][train]  → score 1
Round 2:  [train][TEST][train][train][train]  → score 2
Round 3:  [train][train][TEST][train][train]  → score 3
Round 4:  [train][train][train][TEST][train]  → score 4
Round 5:  [train][train][train][train][TEST]  → score 5
                                  mean ± spread across 5 rounds
```

Every row is used for testing exactly once and for training four times, and you get **five scores**, so you see the *spread*, not one lucky number.

```python
from sklearn.model_selection import cross_val_score, StratifiedKFold

scores = cross_val_score(pipe, X, y, cv=5)
print(scores.round(3).tolist(), round(scores.mean(), 3), round(scores.std(), 3))
# [0.8, 0.838, 0.825, 0.825, 0.788] 0.815 0.018
```

Read: accuracy is about **0.815 give or take 0.018**, and the five folds range from 0.788 to 0.838. That is a far more honest statement than "0.84". Because `pipe` is a **pipeline**, each round re-fits the scaler on that round's training folds only, so there's no leakage inside the loop; this is why cross-validation and pipelines go together.

Better still, control the folds and the metric:

```python
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
f1 = cross_val_score(pipe, X, y, cv=cv, scoring="f1")
print(f1.round(3).tolist(), round(f1.mean(), 3))
# [0.417, 0.462, 0.462, 0.417, 0.3] 0.411
```

`StratifiedKFold` keeps class proportions in every fold, `shuffle=True` with a `random_state` makes it repeatable, and `scoring="f1"` evaluates the metric we actually care about: **F1 of about 0.41**, much less comforting than the 0.815 accuracy, which is the honest story. `cross_validate` returns several metrics at once (`scoring=["accuracy", "f1"]` gave mean accuracy 0.825 and F1 0.411 with those folds).

### Other splitters

| Situation | Use |
|---|---|
| Classification with imbalanced classes | `StratifiedKFold` |
| Several rows per person, user or document | `GroupKFold` (keep each group wholly in one fold, or you leak) |
| Time-ordered data | `TimeSeriesSplit` (always train on the past, test on the future) |
| Very small datasets | `RepeatedStratifiedKFold`, or leave-one-out |

### Tuning with cross-validation, then one final test

To choose hyperparameters, search over candidate settings with cross-validation on the **training** data, then evaluate only the winner on the **test** set, once:

```python
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GridSearchCV

forest = make_pipeline(StandardScaler(), RandomForestClassifier(random_state=0))
search = GridSearchCV(forest, {"randomforestclassifier__max_depth": [3, 5, None]}, cv=5)
search.fit(X_train, y_train)            # tries each depth with 5-fold CV on the training data only
print(search.best_params_)              # the winning setting
print(search.score(X_test, y_test))     # one final look at the held-out test set
```

Step names (lower-cased class names) prefix the setting with a double underscore: `stepname__parameter`. `RandomizedSearchCV` samples settings when the grid is large. The discipline: **tune on train + CV, report on test once.** If the test score disagrees badly with the CV score, suspect leakage or a distribution shift.

### A checklist for an honest evaluation

1. **Baseline first** (dummy model): what does "no skill" score?
2. **Right metric** for the business cost (recall, precision, F1, AUC, not just accuracy)
3. **Stratified** splits for imbalanced data; **grouped** or **time-ordered** splits where rows aren't independent
4. **Pipeline** so preprocessing is fitted inside each fold
5. **Spread**, not a single number: report mean ± standard deviation
6. **One final look** at the held-out test set
7. **Error analysis**: read the mistakes (which rows are missed?), not just the score
8. **Save the pipeline** (`joblib.dump`) with the library versions, and monitor the live metric, because data drifts

### Beyond classical ML

The same discipline carries into LLM applications: the "test set" becomes a curated set of questions with expected answers, the "metric" becomes a rubric or LLM judge, and "cross-validation" becomes repeated runs to see variation (the observability module's evals lesson). The split-baseline-metric-spread habits are the same.

### The whole answer, in one minute

> "I split off a test set first with `train_test_split`, stratified on the target and with a fixed random state, and never use it until the end. Preprocessing and model go into one `Pipeline`, with a `ColumnTransformer` for numeric and categorical columns, so that scalers, imputers and encoders are fitted only on training data and leakage can't happen, and the whole thing can be saved as one object. I compare against a dummy baseline and choose the metric from the business cost: accuracy can be misleading on imbalanced data, where the confusion matrix, precision, recall, F1 and AUC tell the real story, and the decision threshold trades precision against recall. Because one split is noisy, I use stratified k-fold cross-validation through `cross_val_score` on the pipeline to report a mean and spread, tune hyperparameters with a search inside the training data, and evaluate the final model once on the held-out test set."

### Reading the diagram

Four boxes: `data`, `split`, `pipeline` and `metrics`. **The final box is the measurement: not one number from one split but several numbers from several folds, chosen to reflect what the model is for, so that what you report is a range you could expect again on new data.** Say why 84% accuracy was not good news in our example, and what cross-validation adds.

### What an interviewer will push on

*"Why use cross-validation instead of one train/test split?"* "A single split gives one noisy estimate that depends on which rows landed in the test set; k-fold cross-validation trains and evaluates k times so every row is tested once, giving a mean and a spread, and it lets me compare and tune models without touching the final test set."

*"A classifier has 95% accuracy; is it good?"* "Not necessarily: I'd compare with the majority-class baseline, look at the confusion matrix, and report precision, recall and F1 for the minority class, because with a 95/5 imbalance a model that never predicts the rare class already scores 95%."

> **New words**
> - **Cross-validation (k-fold):** repeated train/test rounds over folds.
> - **Fold:** one part of the split data.
> - **Confusion matrix:** counts of true/false positives and negatives.
> - **Precision / recall / F1:** correctness of flags / coverage of positives / their balance.
> - **ROC AUC:** how well scores rank positives above negatives.
> - **Decision threshold:** the probability cut-off for a positive.
> - **`GridSearchCV`:** tries combinations of settings with cross-validation.
> - **Distribution shift:** live data differing from training data.

### Check yourself

**1. With 5 true positives found, 0 false alarms and 16 missed, what are precision and recall?**
Precision 5 ÷ 5 = 1.0; recall 5 ÷ 21 = 0.238.

**2. Why report the standard deviation across folds?**
It shows how much the score varies with the data split, so one lucky number isn't mistaken for reliability.
