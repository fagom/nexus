## The workflow

Define the decision the model will support and the cost of each mistake, then split the data, build a pipeline, choose a baseline, validate and only at the end evaluate on the test set.

## Splitting

The split must imitate use. For data over time, train on the past and test on the future. When several rows belong to one person, keep them on one side with a group split, or the model recognises individuals. For rare classes, stratify.

## Pipelines

`Pipeline` and `ColumnTransformer` make preprocessing part of the model, so scaling and encoding are learned from training folds only and applied identically at prediction time. `OneHotEncoder(handle_unknown="ignore")` copes with categories that appear later.

## Validation

Cross-validation gives a mean and a spread. Tuning on the test set turns it into training data. A dummy classifier shows what "doing nothing" scores; with 1% fraud, predicting "never fraud" is 99% accurate and useless. Look at precision and recall, and choose the decision threshold from costs.

## Worked example

```python
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

numeric = make_pipeline(SimpleImputer(strategy="median"), StandardScaler())
prep = ColumnTransformer([
    ("num", numeric, ["age", "spend"]),
    ("cat", OneHotEncoder(handle_unknown="ignore"), ["country"]),
])
model = make_pipeline(prep, LogisticRegression(max_iter=1000, class_weight="balanced"))
folds = StratifiedKFold(5, shuffle=True, random_state=0)
# scores = cross_val_score(model, X_train, y_train, cv=folds, scoring="average_precision")
```

Median imputation and scaling are fitted inside each fold, so no information from the held-out part leaks in. Average precision suits a rare positive class better than accuracy. A simple linear model comes first: it trains in seconds, its weights can be inspected, and anything more complex has to beat it by enough to justify the cost.

## Testing a model pipeline

Test the code around the model as ordinary software: the same input gives the same features in training and serving, unknown categories and missing values do not raise, and the saved pipeline loads and predicts the same numbers. Add behaviour checks with obvious cases whose direction is known, such as a clearly risky example scoring above a clearly safe one. Compare each candidate with the current model on the same held-out data, overall and per important segment, and require a minimum improvement before replacing it. Record the random seeds and data versions, so that a surprising result can be reproduced instead of argued about.

## Decisions and trade-offs

- **Simple or complex model?** Gradient-boosted trees often lead on tables; linear models are cheaper and easier to explain.
- **Precision or recall** follows from which error costs more.
- **Retraining often** tracks change and adds risk of shipping a bad model.
- **Explainability** may be a legal requirement for decisions about people.

## How it fails

- Leakage: a feature recorded after the outcome, giving suspiciously high scores.
- Preprocessing fitted on all data before splitting.
- Good offline scores and poor live ones because serving computes features differently.
- A model that performs well overall and badly for a subgroup.

## In production

Save the whole pipeline with the library version, the data snapshot and the metrics. Loading a pickled model executes code, so load only your own artefacts. Log inputs and predictions, watch for drift in features and in outcomes, release to a fraction of traffic first and keep the previous version ready. Define what happens when the model is unavailable.

## Debugging it

A score that looks too good is the first thing to distrust. Look for a feature that encodes the answer, preprocessing fitted on all the data, the same person or time period on both sides of the split, or duplicates. A score no better than predicting the most common class suggests the features carry no signal or the labels are wrong. Compare training and validation scores to tell overfitting from underfitting.

## Shipping it

Save the whole fitted pipeline, not only the model, together with the library versions, the feature list and the training data version. Loading a pickle runs code, so load only files you produced. At serving time the inputs must be computed the same way as in training, and you need monitoring for drift and a simple fallback when the model cannot answer.

## Interview follow-ups

**Why cross-validate?** One split can be lucky. Several folds show the average and the spread.

**Where is the test set used?** Once, after choices are made. Tuning on it turns it into training data.

**Which metric for rare positives?** Precision and recall at the threshold you will use, not accuracy.

**What does a pipeline protect against?** Fitting a scaler or encoder on validation data.

Always fit a trivial baseline first. If a model barely beats predicting the average or the commonest class, the extra complexity and monitoring cost are hard to justify, and that comparison is what a reviewer will ask for.

## Check yourself

Why does fitting a scaler before splitting count as leakage even though it never sees the labels? And what would you do if the positive class were one in a thousand?

For the second, stratify the split, choose a metric about the positives, and set the decision threshold from the costs of the two kinds of error.
