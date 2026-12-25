---
title: Training that works again tomorrow
level: advanced
minutes: 14
summary: "From model_final_v2_REAL.pkl to a pipeline that checks its data, compares with the current model, and can be undone at two in the morning."
outcomes:
  - Lay out a training pipeline from data to release
  - Put data checks in the right places
  - Decide fairly whether a new model may replace the old one
  - Record what belongs to a model so that it can be rebuilt
key_points:
  - The result of the work isn't the model but the pipeline that builds it.
  - Bad data don't crash anything. That's why the check comes before training and may stop it.
  - A new model has to beat the current one on the same fresh data, in each important group too.
  - Code, data, settings and model belong together under one version.
  - Automatic retraining is only safe when automatic stopping works too.
references:
  - {kind: article, title: "MLOps: Continuous delivery and automation pipelines in machine learning", url: "https://docs.cloud.google.com/architecture/mlops-continuous-delivery-and-automation-pipelines-in-machine-learning", source: Google Cloud, minutes: 25, why: "Three levels of maturity, from everything by hand to fully automatic. Helps you place your own team."}
  - {kind: docs, title: "MLflow Model Registry", url: "https://mlflow.org/docs/latest/ml/model-registry/", source: MLflow, minutes: 10, why: "What a model registry can do in practice, with versions, tags and aliases."}
  - {kind: article, title: "CRISP-ML(Q)", url: "https://ml-ops.org/content/crisp-ml", source: ml-ops.org, minutes: 15, why: "The life cycle of a project with quality checks in each phase."}
  - {kind: code, title: "Great Expectations", url: "https://github.com/great-expectations/great_expectations", source: GitHub, minutes: 10, why: "A library for writing down expectations of data as tests."}
interview:
  - q: How do you decide automatically whether a newly trained model goes live?
    level: advanced
    a: "I compare it with the current model on the same data, from the most recent weeks, which neither was trained on. It has to be better by a set margin, no important group may get noticeably worse, and calibration, latency and size have to be right. Plus a handful of fixed cases that must always be correct. If it passes, it goes into the shadow and then to 1 percent, not straight to everyone. If it fails, the old one simply stays."
  - q: How often should you retrain?
    level: intermediate
    a: "As often as it helps, and that can be measured. I take a model from three months ago, one from one month ago and one from last week, and test all of them on yesterday. The curve shows how fast it ages. For ads it can be hours, for credit months. On top of that comes a trigger if drift is noticed. I don't go faster than the labels arrive."
---
A company decides on small loans with a model. Ishaan built it a year and a half ago, and it worked well.

In November, more loans suddenly go bad. "Retrain it," says the boss. But Ishaan has left the company. What remains is a file called `model_final_v2_REAL.pkl`.

Which data was it trained on? With what settings? Which rows did he throw out? Nobody knows. **The company has a model and can't build it.**

## What you really deliver

The result of ML work isn't the model. A model gets old. The result is **the way it's made**: a program that anyone can start, and that builds a comparable model from fresh data.

:::slides
title: The pipeline, station by station
nodes:
  d: db 0,0 Data
  c: guardrail 4.2,0 Check data
  t: worker 8.4,0 Train
  v: guardrail 12.6,0 Better than now?
  r: dataset 12.6,3 Registry | version 17
  p: service 6.3,3 Production | version 16
  s: lock 0,3 Stop + message
frames:
  - title: "Look first"
    text: "Are all columns there? Do the amounts look as usual? If not, **stop**. Better an old model than one trained on rubbish."
    links: ["d ~> c", "c ..> s: strange"]
    hot: [c]
  - title: "Train"
    text: "Always the same program, started from the outside, with settings from a file and not from someone's memory."
    links: ["d -> c", "c ~> t: all right"]
    hot: [t]
  - title: "Compete"
    text: "The new model competes against the current one, on the same fresh data. If it doesn't win, the old one stays. **That isn't a failure. It's what the station is for.**"
    links: ["t ~> v", "v ..> s: not better"]
    hot: [v]
  - title: "Put it on the shelf"
    text: "The winner gets a number, along with everything it was made from."
    links: ["v ~> r"]
    hot: [r]
  - title: "Release in steps"
    text: "First in the shadow, then to 1%, then to everyone. Version 16 stays ready, in case it's needed."
    links: ["r ~> p: step by step"]
    hot: [p]
:::

## Look before you train

The pipeline runs every Sunday night. On the third Sunday, this happens.

On Wednesday, another team redesigned the application form. Income now lands in a new column. The old column, `monthly_income`, stays empty. The pipeline fills gaps with 0, as always. It trains. **No error, no red light.** The new model has learned that people with an income of 0 repay well.

Ordinary programs crash on wrong input. Training doesn't. It adapts to it.

:::cards
title: Four checks that cost little and find much
items:
  - {front: "Structure", back: "Are all columns there, with the right type? Finds renamed fields."}
  - {front: "Gaps", back: "`monthly_income` is usually empty in 0.4% of rows, and today in 31%. **Finds our case.**"}
  - {front: "Distribution", back: "Is the average roughly where it was last week? Finds euros in place of cents."}
  - {front: "Quantity and label", back: "Are there about as many rows as usual? Is the share of bad loans believable? Finds half-loaded days, and duplicates."}
:::

Take the limits from your own history, not from your gut. And give every alarm an owner. A check nobody responds to gets switched off after a month.

## Better than what?

The evaluation prints: `new model AUC: 0.812`. Is that good?

You can't say. If the current model gets **0.84 on the same data**, 0.812 is a step back. If you compare with the 0.80 that the old one had *a year ago on other data*, you're comparing apples with oranges.

:::sort
prompt: Is this comparison fair?
buckets: [Fair, Not fair]
items:
  - {text: "Both models on the last four weeks, which neither has seen", into: Fair, why: "Same task, same data, nobody has an advantage."}
  - {text: "New model on fresh data, old one with its figure from back then", into: Not fair, why: "Perhaps the last few weeks were simply easier or harder."}
  - {text: "Both on a random tenth of the new training data's period, which the old one hasn't seen", into: Not fair, why: "The new one knows this period from training, the old one doesn't. Take the time **after** both."}
  - {text: "Both on the same data, and additionally by region and new customers", into: Fair, why: "Even better. An average can hide the fact that one group is doing much worse."}
:::

The condition for release is written down beforehand, and as code:

```python
ok = (
    new.auc >= current.auc + 0.002                  # clearly better, not by chance
    and all(new.auc_by[g] >= current.auc_by[g] - 0.01 for g in GROUPS)
    and abs(new.predicted_rate - actual_rate) < 0.005   # do the probabilities add up?
    and new.p99_ms < 20
)
```

:::quiz
questions:
  - q: "The new model is 0.001 better overall and clearly worse for people under 25. What should the gate do?"
    options: ["Let it through, better is better", "Average the two models", "Train again until it fits", "Hold it back, because an important group loses and the gain could be chance"]
    answer: 4
    why: "Training repeatedly until the test is passed by chance is overfitting by another name."
  - q: "The gate has rejected every new model for six weeks. What's the most likely meaning?"
    options: ["The gate is broken and should be switched off", "All is well", "Something is probably wrong with the data or the training, so have a look", "The old model is perfect"]
    answer: 3
    why: "Once is normal. Six times in a row is a signal. That's why rejections have to be seen too, not just releases."
:::

## A shelf with labels

At two in the morning, something is wrong. You want to go back to yesterday's version. Which file was it?

A **registry** answers that. For each version, it holds everything you need to understand or rebuild it:

| What | Example |
|---|---|
| Model | file and checksum |
| Code | commit `a41f9c` |
| Data | snapshot of 1 December, 2.1 million rows |
| Settings | learning rate, depth, random seed |
| Result | AUC 0.846, by group |
| Condition | version 17, in production since 3 December |

The production service doesn't ask for a file name. It asks for "the version marked `production`". Going back means **moving a pointer**, and that takes seconds.

The features' code belongs to it as well. If version 17 was trained with new features, going back only helps if the features from version 16 are still being computed.

## Let it out in steps

Offline, you can't see everything. Whether the features are computed the same way in production. Whether it's fast enough under load. How people react.

:::compare
title: Three stages of release
tabs:
  - label: Shadow
    text: |
      The new model gets real requests, and its answers are **only stored**.

      **Finds:** wrong features, crashes, slowness, strange scores. Risk: none.

      **Doesn't find:** how people react to it.
  - label: Canary
    text: |
      1% get the new answers. If errors or guardrails rise, it goes back automatically.

      **Finds:** everything that only shows when it's serious. Little damage.
  - label: A/B test
    text: |
      Half and half, for long enough.

      **Finds:** whether it really helps. For loans that takes months, because it takes that long to see who repays.
:::

## When to run it again?

A model describes the past, and that moves away. There are three triggers: a **schedule** (every Sunday), an **alarm** (the data look different), or **enough new labels**.

How often it's worth it can be measured. Take models that are a week, a month and three months old, and test all of them on yesterday. If the three-month-old one is nearly as good, spare yourself the daily effort.

:::note
kind: warning
title: The model writes its own textbook
text: "The loan model rejects people. So you never learn whether they'd have repaid, and next year's training data consist only of those it liked itself. After a few rounds it's very sure and knows very little. A small, controlled share of approvals against the model's advice keeps the picture honest."
:::

:::video
youtube_id: biqYkVf-a7Y
title: "MLOps Explained - What It Is, Why You Need It and How It Works"
channel: TechWorld with Nana
minutes: 26
why: "Looks at it from the DevOps side. Good if you know CI/CD and wonder what's different with models."
:::

:::think
prompt: |
  A pipeline retrains a price model every night and releases it automatically if it's better on yesterday's data. One morning all prices are 20% too low. What could have happened, and which three things would you change?
answer: |
  One possibility: yesterday was a big sale. The new model learned low prices **and** was tested on the same unusual day. There it won easily, because the old one didn't know the sale. The gate worked as built and measured the wrong thing.

  **Three changes:**

  1. **A broader test.** The last four weeks and not just yesterday, plus a few fixed standard cases. Mark sales as a feature, so the model can tell them apart.
  2. **A check of the output.** Compare the new prices with yesterday's. If more than 5% of the products change by more than 10%, a person has to look at it. This check knows nothing about models and would have caught the case.
  3. **Steps in place of a switch.** First 1% of the products, a few hours of watching, then all. And a button to go back that somebody has pressed before in practice.
:::
