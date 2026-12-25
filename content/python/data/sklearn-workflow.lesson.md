---
title: An exam with new questions
level: intermediate
minutes: 12
summary: "Whoever gets the practice questions in the exam proves nothing. The same goes for models. Separate, prepare, train, check, in an order in which nothing leaks through."
outcomes:
  - Build a clean run from data to evaluation
  - Prevent leaks with a pipeline
  - Read a cross-validation
  - Always compare with something simple
key_points:
  - Put the test data aside before you look at anything.
  - Whatever learns something (scaling, filling too) belongs in the pipeline.
  - Several folds instead of one lucky number.
  - Accuracy means nothing without a baseline.
  - The test set is opened once.
references:
  - {kind: docs, title: "Getting Started", url: "https://scikit-learn.org/stable/getting_started.html", source: scikit-learn, minutes: 12, why: "fit, predict, pipeline and evaluation on one page."}
  - {kind: docs, title: "Common pitfalls and recommended practices", url: "https://scikit-learn.org/stable/common_pitfalls.html", source: scikit-learn, minutes: 15, why: "Shows leaks with code, right and wrong next to each other. Required reading."}
  - {kind: docs, title: "Cross-validation", url: "https://scikit-learn.org/stable/modules/cross_validation.html", source: scikit-learn, minutes: 20, why: "Which way of splitting for groups, times and rare classes."}
  - {kind: docs, title: "Pipelines and composite estimators", url: "https://scikit-learn.org/stable/modules/compose.html", source: scikit-learn, minutes: 15, why: "ColumnTransformer for tables with numbers and text."}
interview:
  - q: What's data leakage? Give an example from preprocessing.
    level: intermediate
    a: "Information that wouldn't be available at the time of prediction gets into training. The classic is to scale all the data and split it afterwards. Then mean and spread of the test data are already contained. Worse is selecting features on all the data, with random numbers you can get brilliant results like that. A pipeline prevents it, because in each fold every step is learned only on the training part."
  - q: 99 percent accuracy. Good?
    level: beginner
    a: "I can't say without knowing the distribution. If 1 percent of cases are fraud, a model that always says no fraud has 99 percent too. So I compare with a dummy model, and look at precision and recall for the rare class, or the precision-recall curve. And I ask what a missed case costs, and what a false alarm costs."
---
A student is preparing for an exam. If the teacher asks **exactly** the practice questions, a good mark proves only that the student learned them by heart. Whether they've *understood*, only new questions show.

A model is such a student. It can learn by heart incredibly well. So the first line is always this one:

```python
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import train_test_split

X, y = load_breast_cancer(return_X_y=True, as_frame=True)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.25, stratify=y, random_state=0)
```

`stratify=y`: both parts contain the same share of ill people. `random_state`: the same split tomorrow too.

And now **don't look at** `X_test` any more. Not even briefly.

## Three words for everything

:::cards
title: The language of scikit-learn
items:
  - {front: "`fit(X, y)`", back: "Learns something from the data. For a model the weights, for a scaler mean and spread."}
  - {front: "`predict(X)` / `predict_proba(X)`", back: "Applies what's been learned. A class, or a probability."}
  - {front: "`transform(X)`", back: "Converts, with what was learned in fit. Not newly learned!"}
:::

Whether logistic regression or random forest: always these three. So you can swap a model by changing one line.

## Where it leaks

Many models want columns on a similar scale. So scale. It's obvious, and wrong:

:::compare
title: One line makes the difference
tabs:
  - label: Wrong
    text: |
      ```python
      from sklearn.preprocessing import StandardScaler

      X_scaled = StandardScaler().fit_transform(X)      # ALL the data
      # … and only then split
      ```
      Mean and spread contain the test data. The exam questions have shone through a little.
  - label: Right
    text: |
      ```python
      from sklearn.pipeline import make_pipeline
      from sklearn.linear_model import LogisticRegression

      model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
      model.fit(X_train, y_train)
      ```
      The pipeline learns the scaler **only** from what it gets in `fit`. When predicting, it only applies it.
:::

:::slides
title: What flows where?
nodes:
  tr: dataset 0,0 Training
  te: lock 0,2.8 Test | locked away
  sc: worker 4.4,0 Scaler
  m: model 8.8,0 Model
  s: panel 8.8,2.8 Score
frames:
  - title: "fit"
    text: "The scaler learns from the training data, the model from the scaled training data."
    links: ["tr ~> sc: fit", "sc ~> m: fit"]
    hot: [sc]
  - title: "predict"
    text: "The test data goes through the **already learned** scaler. Nothing's learned any more."
    links: ["te ~> sc: transform", "sc ~> m: predict", "m ~> s"]
    hot: [te]
:::

With scaling the damage is small. With **selecting features**, it's enormous: whoever picks the 20 "best" out of 10,000 columns of random numbers, on all data, gets 80 or 90% accuracy in the test. With pure chance.

:::quiz
questions:
  - q: "Which of these belongs **in** the pipeline?"
    options: ["Trimming spaces from names", "Filling gaps with the median", "Renaming columns", "Deleting duplicate rows"]
    answer: 2
    why: "The median is learned from the data. Trimming is the same for every row, without knowing the others. The question is always: does this step look at other rows?"
  - q: "The same patient has five rows. You split at random. What happens?"
    options: ["Nothing", "Some of their rows are in training, some in the test. The model recognises the patient, not the illness", "It gets slower", "stratify solves it"]
    answer: 2
    why: "Split by patient: `GroupKFold`. Otherwise the result's wonderful until the first new patient comes."
:::

## Several exams instead of one

One split can be lucky or unlucky. **Cross-validation:** divide the training data into five parts. Five times, train on four and test on the fifth, each time a different one.

```python
from sklearn.model_selection import cross_val_score

scores = cross_val_score(model, X_train, y_train, cv=5)
print(f"{scores.mean():.3f} ± {scores.std():.3f}")
```

:::slides
title: Five folds
frames:
  - title: "Round 1"
    text: "The first part is the exam."
    viz:
      - {type: array, values: [test, train, train, train, train], tones: {0: amber, 1: blue, 2: blue, 3: blue, 4: blue}}
  - title: "Round 2"
    text: "The second. The pipeline's learned from scratch, **including the scaler**."
    viz:
      - {type: array, values: [train, test, train, train, train], tones: {1: amber, 0: blue, 2: blue, 3: blue, 4: blue}}
  - title: "At the end"
    text: "Five numbers. If they lie far apart, one single one would have been a game of chance."
    viz:
      - {type: array, values: [0.98, 0.96, 0.99, 0.97, 0.98], tones: {0: found, 1: found, 2: found, 3: found, 4: found}}
:::

If model A has 0.975 ± 0.012 and B has 0.979 ± 0.014, you **don't** know whether B is better.

## Better than what?

```python
from sklearn.dummy import DummyClassifier

base = cross_val_score(DummyClassifier(strategy="most_frequent"), X_train, y_train, cv=5)
print(f"{base.mean():.3f}")            # about 0.63
```

A "model" that always says the most frequent thing gets 63% here. If yours has 65%, it hasn't learned much. With fraud (1 in 1,000), it'd be 99.9%, and you'd have found not a single one.

So look at **which** mistakes there are:

```python
from sklearn.metrics import classification_report

model.fit(X_train, y_train)
print(classification_report(y_test, model.predict(X_test)))
```

- **precision:** of those I flagged, how many were right?
- **recall:** of the real ones, how many did I find?

Which one matters depends on what's worse: a missed illness, or a needless examination?

## Real tables: numbers and text

```python
from sklearn.compose import make_column_transformer, make_column_selector
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder

prepare = make_column_transformer(
    (make_pipeline(SimpleImputer(strategy="median"), StandardScaler()),
     make_column_selector(dtype_include="number")),
    (OneHotEncoder(handle_unknown="ignore"), make_column_selector(dtype_exclude="number")),
)
full = make_pipeline(prepare, LogisticRegression(max_iter=1000))
```

`handle_unknown="ignore"`: in operation, a city turns up that wasn't in training. Without this setting, it crashes.

:::order
prompt: "The whole run"
items:
  - "Put the test data aside"
  - "Measure a simple baseline"
  - "Pipeline with preparation and model"
  - "Compare variants with cross-validation"
  - "Train the chosen one on all the training data"
  - "Open the test set **once**"
why: "If you look at the test result, change something and look again, the test becomes training. After twenty rounds, the number is too good, and you don't notice."
:::

:::sort
prompt: How do you split?
buckets: [At random (stratified), By time, By group]
items:
  - {text: "Photos of flowers, all independent", into: At random (stratified), why: "No connection between the rows."}
  - {text: "Predict turnover", into: By time, why: "Train on the past, test on the future."}
  - {text: "Several X-rays per patient", into: By group, why: "One person, one side."}
  - {text: "Will this customer leave next month?", into: By time, why: "Only what was known up to then."}
:::

:::note
kind: tip
title: What to begin with for tables
text: "Logistic or linear regression as an understandable start. Then `HistGradientBoostingClassifier`: works well with default settings, takes gaps and needs no scaling. For tables, such tree methods are still hard to beat."
:::

Save the **whole** pipeline (`joblib.dump(full, "model.joblib")`), not only the model. Whoever rebuilds the preparation by hand in operation does it slightly differently. And only ever load such files from sources you trust: they can execute code.

:::video
youtube_id: fSytzGwwBVw
title: "Machine Learning Fundamentals: Cross Validation"
channel: StatQuest with Josh Starmer
minutes: 6
why: "Cross-validation in six minutes, drawn, without formulas."
:::

:::think
prompt: |
  A colleague reports 98% accuracy in predicting which customers cancel. In the table, there's a column "last_contact_reason". Why do you get suspicious? What do you ask, and what do you check?
answer: |
  98% for human behaviour is **too good**. The first thought should be a leak, not a success.

  `last_contact_reason` might contain "cancellation". The customer calls, cancels, and the hotline enters the reason. So the column contains the answer. In the training data the value is already there because it's an old record. On the day of the prediction it'd be empty.

  What to check:

  1. **Which column carries the result?** With `permutation_importance`: if a single one explains nearly everything, look at it.
  2. **When is each column written?** Before or after the event? Ask someone who works with the system. That isn't in the data.
  3. Leave out the column. If it falls from 98% to 74%, that was it. And 74% might be really useful!
  4. How was it split? At random over time, the same customer in both parts?
  5. What does the dummy say? With 2% cancellations, 98% is worthless.

  The clean way is to build the table *as it looked on a cut-off date*: only columns with the state on 1 March, and the question "did they cancel between 1 March and 1 April?".

  Leaks aren't found by better models but by someone who asks: **"would we have known that then?"**
:::
