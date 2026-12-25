---
title: When a model quietly gets worse
level: advanced
minutes: 14
summary: "All dashboards are green, and still losses are rising. What to watch on a model, how to cope with late labels, and what to do at two in the morning."
outcomes:
  - Tell data drift, concept drift and a broken pipeline apart
  - Monitor input, scores and results with suitable numbers
  - Deal with labels that arrive only weeks later
  - Go through an alarm in a sensible order
key_points:
  - A model doesn't throw an error when it's wrong. It answers just as fast and just as sure as before.
  - Watch three places, namely what goes in, what comes out, and later what was true.
  - Most sudden alarms are a broken source, not a changed world.
  - Labels often come late. Until then, stand-ins and a small, quickly checked sample help.
  - Retraining is the last step, not the first.
references:
  - {kind: article, title: "Data Distribution Shifts and Monitoring", url: "https://huyenchip.com/2022/02/07/data-distribution-shifts-and-monitoring.html", source: Chip Huyen, minutes: 40, why: "The most thorough free text on the subject, with definitions, causes and countermeasures."}
  - {kind: article, title: "What is data drift in ML?", url: "https://www.evidentlyai.com/ml-in-production/data-drift", source: Evidently AI, minutes: 20, why: "Compares methods for measuring it and says when an alarm is worth it."}
  - {kind: article, title: "What is concept drift in ML?", url: "https://www.evidentlyai.com/ml-in-production/concept-drift", source: Evidently AI, minutes: 15, why: "Sudden, gradual and recurring change, with examples."}
  - {kind: article, title: "A Practical Guide to Maintaining Machine Learning in Production", url: "https://eugeneyan.com/writing/practical-guide-to-maintaining-machine-learning/", source: Eugene Yan, minutes: 15, why: "A short list of habits that prevent most incidents."}
interview:
  - q: What's the difference between data drift and concept drift?
    level: intermediate
    a: "With data drift, different inputs arrive, but the relationship stays the same. We suddenly have many young customers, for example. With concept drift, the same inputs mean something different. A new trick by fraudsters, so that payments that used to be harmless are now fraud. I can see the first one in the input, without labels. For the second I need labels, or at least a signal that depends on the result. That's why it's more dangerous."
  - q: Your fraud model's labels take six weeks. How do you monitor it?
    level: advanced
    a: "In layers. Within minutes, I see the distribution of the inputs and of the scores. Within a day, I have stand-ins, such as customer complaints or the results from the manual review. In addition I send a small random sample to the review team every day, including payments with a low score, so I get honest labels for the area where the model is sure. And after six weeks, the exact calculation follows for each week. I also calibrate how complete the labels usually are after one, two and three weeks."
---
A payments company has a model against fraud. Launched in January, very good. In August, the finance department asks: "Why have losses risen by 4 crore rupees since last quarter?"

The engineer on call opens the dashboard. Response time: green. Error rate: 0%. Servers: healthy.

**All true. And the model has been wrong for months.**

An ordinary program that breaks throws errors. A model that breaks says "3% risk", as fast and as calmly as always. You have to look for it yourself.

## What can have changed?

:::compare
title: Three quite different causes
tabs:
  - label: The data differ
    text: |
      **Data drift.** Other people or situations are arriving. The app is now available in villages where many use old phones. The model knew hardly any.

      The relationship still holds, but the model is on unknown ground.
  - label: The meaning differs
    text: |
      **Concept drift.** The same payment means something else today. Fraudsters now call old people and get them to transfer the money **themselves**. Known phone, known place, normal amount.

      Every feature looks harmless, because it used to be.
  - label: Something's broken
    text: |
      **No drift at all.** A source supplies empty fields, a unit has changed, a job is stuck.

      **The most common cause when something happens suddenly.** The world rarely changes on a Tuesday at 2:14 p.m.
:::

:::sort
prompt: What is it probably?
buckets: [Data drift, Concept drift, Broken pipeline]
items:
  - {text: "Since the deployment at 11 a.m., `device_age` is 0 for everyone", into: Broken pipeline, why: "Sudden, everyone, one round value. Look at what was deployed."}
  - {text: "Since the advertising campaign, twice as many first-time users", into: Data drift, why: "Different people, but new customers still behave like new customers."}
  - {text: "\"Working from home\" in job adverts used to be a sign of fraud, and now it's normal", into: Concept drift, why: "Same words, different meaning."}
  - {text: "In December, amounts are higher than usual", into: Data drift, why: "It comes back every year. So compare with last December, not with November."}
:::

## Three lookouts

:::slides
title: Where you see something, and how soon
nodes:
  x: doc 0,1.5 Payment | 300 features
  m: model 5,1.5 Model
  s: panel 10,1.5 Score | 0.04
  w: clock 14.6,1.5 Truth
  g: search 5,4 Monitoring
frames:
  - title: "1. What goes in"
    text: "Do the features look as they did in training? You can see this **within minutes**, without any labels. It only says \"something is different\", not \"something is wrong\"."
    links: ["x ~> m", "x ..> g: distribution"]
    hot: [x, g]
  - title: "2. What comes out"
    text: "Usually 0.6% of payments are flagged. Today it's 7%. The score combines all 300 features into **one** curve. If you can build only one alarm, build this one."
    links: ["m ~> s", "s ..> g: distribution"]
    hot: [s, g]
  - title: "3. What was true"
    text: "Only this tells you whether the model is **wrong**. But it takes weeks for a customer to notice the fraud and report it."
    links: ["s -> w: weeks later", "w ..> g: hit rate"]
    hot: [w, g]
:::

For lookout 1, you compare two histograms: training and today. One number for the difference is **PSI** (*population stability index*). As a rule of thumb: below 0.1 it's quiet, from 0.25 it's worth a look. Don't treat that as a law.

And above all: **with 300 features, something always goes off.** Whoever sets an alarm on all of them has a full inbox after a week and ignores everything. So watch the ten most important features closely, and for the rest only things like "suddenly empty".

:::quiz
questions:
  - q: "All the inputs look as they did in training, and the scores too. Can the model still have got worse?"
    options: ["Yes, if the same inputs now mean something different", "No, then all is well", "Only if the servers are overloaded", "Only if someone changed the model"]
    answer: 1
    why: "That's the treacherous part of concept drift. The telephone trick looks like a normal payment, both to the model and to lookouts 1 and 2. Only the truth shows it."
  - q: "A feature has a PSI of 0.4, and the hit rate stays the same. What do you do?"
    options: ["Retrain at once", "Switch the model off", "Have a look at what's behind it, and otherwise leave it", "Remove the feature"]
    answer: 3
    why: "Drift is a hint, not damage. Perhaps the feature hardly matters, or the model copes well with it."
:::

## When the truth comes late

Follow one payment. On 12 May, a pensioner transfers ₹4,200. The model says 0.04. Approved. On 29 May, their son sees the message. On 3 June they report it. **On 20 June the label is in the database.**

If you calculate on 1 June how well May went, May looks splendid. Most of the fraud simply hasn't been reported yet. **The freshest numbers always look the best.** So only compare weeks of the same age, or calculate how much is usually still to come.

To avoid flying blind for six weeks:

- **Stand-ins.** Complaints, calls to the hotline, results from the review team. Not exact, but there tomorrow.
- **A small honest sample.** Every day, 200 random payments go to the review team, including those the model considers harmless. That's the only way you find what it **overlooks**.

## 2:14 in the morning

> **fraud-scoring: flag rate 0.6% → 7.2% in the last hour**

The reflex: "The model has drifted. Retrain!" That's almost always wrong. If the input is broken, you're training a new model on broken input.

:::order
prompt: What do you do, in what order?
items:
  - "Limit the damage: raise the threshold or switch to the previous rule, so that customers can pay"
  - "Look at what was deployed or changed in the last few hours, with others too"
  - "Look at the inputs: is one feature empty, constant or shifted?"
  - "Split it up: all customers, or only one country, one app version?"
  - "Only if the source is fine: is the world really different? Then collect data and retrain"
why: "First stop the bleeding, then look for the cause, and go from the most frequent to the rare. In most cases you're finished at step 3."
:::

That this is possible in the night has to be prepared by day: a button for the fallback rule, the previous version ready to go, and a page that says who owns which source.

:::cards
title: What fits which finding?
items:
  - {front: "A source is broken", back: "Repair the source. Until then, replace the feature with a neutral value or use the version without it. **Don't retrain.**"}
  - {front: "The order is right, but the probabilities are too low", back: "**Recalibrate.** A small correction on top, without touching the model. Done in an hour."}
  - {front: "Other people are using it", back: "Collect examples from the new group and train with them. Until then, set a more careful limit for that group."}
  - {front: "A new trick by fraudsters", back: "Straight away a **rule** by hand, because the model needs examples and there are only 30. Then new features, then train."}
:::

:::note
kind: tip
title: Try it out before it's serious
text: "Set one feature to 0 for 1% of the traffic in a test environment, and see which alarm goes off and when. If none does, you've found a gap on a quiet afternoon and not in August."
:::

:::video
youtube_id: uOG685WFO00
title: "ML Drift: Identifying Issues Before You Have a Problem"
channel: Fiddler AI
minutes: 15
why: "Goes through kinds of drift and ways of measuring them. From a provider of such tools, so leave out the advertising."
:::

:::think
prompt: |
  A model predicts the demand for bread in 400 supermarkets. Lately, 15% more bread has been thrown away. Input and predictions look normal. You find that since May, 60 shops have had a bakery next door. What kind of change is this, why did nobody notice, and what do you do today, this week and this quarter?
answer: |
  **Concept drift**, in 60 of 400 shops. The same inputs (weekday, weather, last week's sales) now mean less demand. The average over all the shops hardly moved, so nobody noticed. And input monitoring can't see it, because the bakery isn't in any feature.

  **Today:** a manual reduction for the 60 shops, based on their last two weeks. A rule, no model.

  **This week:** monitor the error **per shop** and not only on average. The labels are quick here, because by evening you know what was sold. An alarm "error more than twice as large as usual for five days" would have reported it in May.

  **This quarter:** weight recent weeks more strongly in training, so the model adapts by itself. Add a feature for competitors nearby. And think about whether waste counts in the goal at all: too much and too little bread probably don't cost the same.
:::
