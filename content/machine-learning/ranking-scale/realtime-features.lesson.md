---
title: Features in seconds
level: staff
minutes: 14
summary: "Whether a payment at 2:14 a.m. is fraud depends on what happened with the card in the last five minutes. How such numbers come about, and which ones you should do without."
outcomes:
  - Divide features by how fast they become outdated
  - Count windows in a stream correctly, including late events
  - Prevent training and production from drifting apart
  - Notice when a healthy job delivers nonsense
key_points:
  - Not everything has to be fresh. Ask for each feature what one hour of delay costs.
  - A stream counts continuously, a batch counts afterwards. You nearly always need both.
  - Log which features the model really saw, and train with that.
  - Watch the values and not just the job. Green and wrong is the usual case.
  - For every feature there has to be a plan for what happens when it's missing.
references:
  - {kind: article, title: "Real-time machine learning: challenges and solutions", url: "https://huyenchip.com/2022/01/02/real-time-machine-learning-challenges-and-solutions.html", source: Chip Huyen, minutes: 35, why: "Separates live prediction from live learning and sorts the steps on the way there."}
  - {kind: article, title: "Self-serve feature platforms: architectures and APIs", url: "https://huyenchip.com/2023/01/08/self-serve-feature-platforms.html", source: Chip Huyen, minutes: 30, why: "Compares how several companies have built such platforms."}
  - {kind: docs, title: "Timely Stream Processing", url: "https://nightlies.apache.org/flink/flink-docs-stable/docs/concepts/time/", source: Apache Flink, minutes: 12, why: "Event time, processing time and watermarks, explained by the people who built it."}
  - {kind: article, title: "Real-time Machine Learning For Recommendations", url: "https://eugeneyan.com/writing/real-time-recommendations/", source: Eugene Yan, minutes: 20, why: "When real time is worth it and when it isn't, with examples from China and the US."}
interview:
  - q: How do you compute "number of payments in the last 5 minutes" for 40 million cards?
    level: staff
    a: "With a stream job, partitioned by card. For each card I keep small buckets, for example one per 10 seconds, and the result is the sum of the last 30. That needs little memory, and old ones expire by themselves. The result goes into a fast store. Since the current payment may not be in the stream yet, I add it in the service. For late events I decide on a limit. And I log the value with the decision, so that training sees the same one."
  - q: How do you decide which features need to be real time?
    level: staff
    a: "I measure it. I take logged data, make the feature artificially one minute, one hour and one day old, and look at how much worse the model gets. Usually a handful of features lose a lot and the rest almost nothing. Those few go into the stream, the others into the nightly batch. I repeat it once a year, because streams that nobody needs any more cost money every day."
---
2:14 in the morning. Someone in Surat is trying to buy vouchers for ₹48,000 with Kavya's card. The payment company has 80 milliseconds.

What would you want to know? What Kavya usually spends: yes. But above all: **there have been six attempts with this card in the last four minutes, from three cities.**

That's the decisive fact. And it's four minutes old. A table that's filled at night doesn't know it.

## Two kinds of question

Ask a shopkeeper: "How much did you sell last year?" They look in the books. Then: "How many people are in the shop right now?" The books don't help there. For that, somebody has to **count along** at the door.

:::slides
title: Looking back and counting along
nodes:
  e: stream 0,1.5 Payments
  b: db 5,0 Batch | overnight
  s: worker 5,3 Stream | continuous
  o: cache 10.4,1.5 Online store
  f: service 15,1.5 Fraud check
frames:
  - title: "Batch: the books"
    text: "Once a night, over everything: average amount in 90 days, usual cities. Exact, cheap, up to a day old."
    links: ["e -> b", "b ~> o: avg_90d = ₹1,240"]
    hot: [b]
  - title: "Stream: the person at the door"
    text: "Every payment is counted when it arrives. A window of five minutes, updated within seconds."
    links: ["e ~> s", "s ~> o: count_5m = 6"]
    hot: [s]
  - title: "Together"
    text: "The check fetches both in one query. Only the **ratio** is telling: ₹48,000 against the usual ₹1,240, and the sixth attempt."
    links: ["o ~> f: 150 features, 10 ms"]
    hot: [f]
:::

## Counting is harder than it sounds

How do you count "in the last five minutes" for 40 million cards without storing every payment? You divide time into small **buckets** of ten seconds. For each card you keep the last 30 of them. Result: add up 30 numbers. What's too old falls out by itself.

And there's a question that you only notice with real data: **what is "now"?**

:::compare
title: A payment is made at 2:10 and arrives at 2:13
tabs:
  - label: By arrival
    text: |
      It counts at 2:13. Simple.

      But if the connection was down for ten minutes, a hundred payments arrive **at the same time**, and it looks like an attack.
  - label: By time of the event
    text: |
      It counts at 2:10. That's true to reality.

      But the window up to 2:12 has already been counted. How long do you wait for stragglers? That limit is called a **watermark**. Waiting for longer is more exact, and slower.
  - label: What counts here
    text: |
      For **fraud**, an answer now is worth more than a perfect one in a minute. So count straight away, and correct later.

      And in training, take what the system had counted **at that time**, not what was true in hindsight.
:::

:::quiz
questions:
  - q: "The current payment isn't in the stream yet when the check runs. What do you do?"
    options: ["Add it in the check itself, and do exactly the same in training", "Wait until it's there", "Ignore it, one more or less doesn't matter", "Estimate it"]
    answer: 1
    why: "Waiting costs the 80 ms. And if training counts it and production doesn't, every value is off by one, which matters a lot with small numbers."
  - q: "Why buckets of 10 seconds, and not simply a list of all payments?"
    options: ["It's more exact", "Fixed, small memory per card, no matter how much happens", "Buckets are required by law", "Because payments always come in tens"]
    answer: 2
    why: "Under attack, a single card can have thousands of payments. The buckets don't grow with that. The price is an inaccuracy of up to ten seconds."
:::

## Stop reconstructing

The model finds 96% of fraud in the test and 61% in production. You know this story. The features were computed twice, in training in SQL, live in the stream, and with streams it's especially hard to reproduce afterwards what the counter showed at 2:14:07. Was the job three seconds behind at that moment?

**Don't try.** When making the decision, simply write down what the model saw:

```json
{"payment": "p_91", "time": "02:14:07.312",
 "features": {"count_5m": 6, "avg_90d": 1240, "cities_1h": 3},
 "model": "v17", "score": 0.93}
```

Six weeks later the label is added. That's a training row that's **guaranteed** to match reality. All delays and gaps are already in there.

For a brand-new feature, there's no such log. Then you let it run along for a few weeks without the model using it. If you can't wait, you replay the old stream through **the same** job.

## The bill

After a year, the platform has 640 features in real time and costs ₹2.3 crore a month. Meera does something simple: they take logged data, make each feature artificially **a day old**, and look at how much worse the model gets.

:::bars
title: Loss of hit rate if the feature is a day old
unit: "%"
caption: "An example. Of 640, 38 made a difference worth mentioning."
items:
  - {label: "Payments in 5 minutes", value: 21}
  - {label: "Cities in the last hour", value: 14}
  - {label: "Average over 90 days", value: 0.1}
  - {label: "Age of the account", value: 0}
:::

:::sort
prompt: How fresh does it have to be?
buckets: [Seconds, Once a day]
items:
  - {text: "Failed PIN attempts in the last 10 minutes", into: Seconds, why: "Tomorrow the money's gone."}
  - {text: "Average spending in 90 days", into: Once a day, why: "One day changes a ninetieth of it."}
  - {text: "The customer's last three videos", into: Seconds, why: "They say what someone wants right now."}
  - {text: "How long someone has been a customer", into: Once a day, why: "It's enough to store the starting date, then you don't need to compute anything at all."}
:::

## All green, all wrong

On a Wednesday, the model rejects every ninth payment and not every two hundredth. At noon, 4,000 people have called.

The dashboard: job is running. No errors. No backlog. Everything is healthy.

A partner had changed its app, and amounts now came in **paise instead of rupees**. The job added up perfectly. Only the numbers were a hundred times too large.

:::cards
title: What to watch in addition to "is it running?"
items:
  - {front: "Distribution", back: "Median, spread, share of zeros. Compared with the same time last week, not with yesterday, because Sundays are different."}
  - {front: "Age", back: "How old is the value that the model gets? Measure it **at the reader's end**. The job may be up to date, and still nothing arrives."}
  - {front: "Gaps", back: "Share of requests with a missing value. Rises quietly when a key changes."}
  - {front: "Comparison", back: "Recompute a sample in the batch and compare with the stream. Differences show mistakes in one of the two."}
:::

And decide **beforehand** what applies when a value is missing or too old. Not simply 0! "0 payments in 5 minutes" means "all quiet", and that's exactly wrong if the counter has failed. Better a marker "unknown", with which the model has also been trained, and a stricter rule for large amounts until the counter's back.

:::video
youtube_id: FFAe04fD4fM
title: "Building Production Ready Batch, Streaming, and Real-Time ML Features In Jupyter Notebooks"
channel: Arize AI
minutes: 26
why: "Shows all three kinds of feature with code, and how one definition is used for each."
:::

:::think
prompt: |
  A taxi app wants the feature "free drivers within 2 km" for predicting the waiting time. 200,000 drivers send their position every 4 seconds. Which path do you choose: compute continuously for every place, or only when somebody asks? How do you store it for training, and what if positions fail to arrive?
answer: |
  **Only when somebody asks.** Every 4 seconds the count for every place in the country would change, and hardly anyone asks for most of them. So keep only the **current position** of each driver in memory, ordered by map cells (for example H3). For a request, look through the few cells around it and count. That takes a few milliseconds.

  So it's a third kind of feature besides batch and stream: computed **on request**, from data that a stream keeps fresh. 50,000 updates a second are easily divided by region.

  **For training:** log the number with each request. It can hardly be reconstructed afterwards, because you'd have to store all positions of all drivers.

  **If positions fail:** each has a time stamp. Whoever hasn't reported for 30 seconds is no longer counted. If suddenly half of a cell is missing, that's probably a network problem and not a sudden end of the shift. So measure the **share of outdated positions** as well and give it to the model. Then it can become more careful, and the app says "about 5 to 10 minutes" in place of "3".
:::
