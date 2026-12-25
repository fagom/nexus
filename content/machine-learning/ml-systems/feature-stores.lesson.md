---
title: Feature stores, or one number calculated twice
level: advanced
minutes: 14
summary: "94% in the test, 61% in production. The reason is often that training and serving calculate the same feature differently. How to prevent that, and when you need a feature store for it."
outcomes:
  - Explain training-serving skew with an example and find it
  - Say what the online store and the offline store are each for
  - Join features correctly to a point in time
  - Decide whether a feature store is worth it for you
key_points:
  - The most common cause of "good in the test, bad in production" is features that are calculated twice in different ways.
  - The online store answers "what's true now?", the offline store "what was true then?".
  - One definition has to feed both. Two stores with two definitions solve nothing.
  - For training, take the last value before the event. Otherwise the model sees the future.
  - The simplest protection is to log in production what the model saw, and train on that.
references:
  - {kind: article, title: "Feature Stores: A Hierarchy of Needs", url: "https://eugeneyan.com/writing/feature-stores/", source: Eugene Yan, minutes: 20, why: "Sorts the needs from access through serving to correctness. Helps you see how much of it you need."}
  - {kind: docs, title: "Point-in-time joins", url: "https://docs.feast.dev/getting-started/concepts/point-in-time-joins", source: Feast, minutes: 5, why: "The join explained in two pictures, including how old a value may be."}
  - {kind: docs, title: "Introduction to Feast", url: "https://docs.feast.dev/", source: Feast, minutes: 10, why: "The best-known open source feature store. Shows what such a system does and doesn't do."}
  - {kind: article, title: "Rules of Machine Learning, rule 29", url: "https://developers.google.com/machine-learning/guides/rules-of-ml#rule_29_the_best_way_to_make_sure_that_you_train_like_you_serve_is_to_save_the_set_of_features_used_at_serving_time_and_then_pipe_those_features_to_a_log_to_use_them_at_training_time", source: Google, minutes: 3, why: "The advice to save the features used when serving, and to train with them."}
interview:
  - q: A model is much worse in production than offline. How do you find out whether it's the features?
    level: advanced
    a: "I log, for a sample of live requests, exactly the features that went into the model. Then I compute the same features for the same requests with the training pipeline and compare them column by column. If one deviates, I've found it. Typical causes are different time zones, different handling of missing values, windows that include the current event, or online values that are hours old. If everything matches, I look for leakage or a changed population."
  - q: When don't you need a feature store?
    level: advanced
    a: "If there's one model, one team and the features come with the request or are computed overnight. Then a shared library, a table and a Redis are enough. It pays off when several models want the same features, when they have to be fresh within minutes, and when correct history for training is hard. I'd introduce the principles straight away, one definition and correct times, and the product only when the pain is there."
---
A payments company builds a model against fraud. A data scientist works on it for two months, in Python on the data warehouse. In the test it catches **94%** of the cases.

A backend team builds it into the payment service, in Java. It goes live. **61%.**

The model file is identical, down to the last byte. So what's different?

## The same feature, twice

One feature is called `payments_last_hour`. In Python, someone wrote: "in the last 60 minutes, without the current payment, in UTC." In Java, someone else wrote: "since the start of the hour, with the current one, in local time."

Both sound right. For a payment at 14:05, one counts an hour and the other five minutes. **The model gets numbers that it never saw in training, under a familiar name.** Nothing crashes. It just decides badly.

This is called **training-serving skew**, and it's one of the most common reasons why models disappoint.

:::cards
title: Where two calculations drift apart
items:
  - {front: "Missing values", back: "In training, empty becomes the average. In production, empty becomes 0. For the model, \"0 days old\" means a brand-new account, so highly suspicious."}
  - {front: "Freshness", back: "In training, the value was exact to the second. In production it comes from a table that's refreshed every six hours."}
  - {front: "Rounding and units", back: "Rupees here, paise there. A factor of 100 that no test finds, because both are numbers."}
  - {front: "A changed source", back: "Another team renames a field. The training reads the old data and carries on. Production has been getting only empties since Tuesday."}
:::

## Two stores with two questions

When a payment is waiting, there are perhaps 12 ms for all the features. Nobody can go through a table with billions of rows in that time. So you calculate **in advance** and only look the result up.

In training you need something quite different: for 40 million old payments, the values **as they were then**. That's why there are two stores.

:::slides
title: One definition, two stores
nodes:
  e: stream 0,1.5 Events | payments
  d: doc 4.2,1.5 Definition | in one place
  live: cache 8.8,0 Online store | latest value
  of: db 8.8,3 Offline store | all values with times
  s: service 13.4,0 Fraud check
  t: worker 13.4,3 Training
frames:
  - title: "Written once"
    text: "What `payments_last_hour` means is written down in one place. The code that computes it belongs to this one definition."
    links: ["e -> d"]
    hot: [d]
  - title: "Online: what's true now?"
    text: "The latest value per customer goes into a fast key-value store. The check fetches 40 features in a few milliseconds."
    links: ["d ~> live", "live ~> s: under 12 ms"]
    hot: [live]
  - title: "Offline: what was true then?"
    text: "The same value is also stored with its time and never overwritten. That's how a history comes about."
    links: ["d ~> of", "of ~> t: millions of rows"]
    hot: [of]
  - title: "The point of it all"
    text: "Both sides get their number **from the same calculation**. If the definition changes, it changes for both."
    links: ["e -> d", "d ~> live", "d ~> of", "live -> s", "of -> t"]
    hot: [d]
:::

A feature store is a product that provides these three things: definitions, two stores, and the way between them. The heart of it is the **one definition**. If you buy two beautiful stores and still fill them with two pieces of code, you've gained nothing.

:::quiz
questions:
  - q: "Why isn't the online store enough for training?"
    options: ["It's too slow", "It can't hold numbers", "It's too expensive to read", "It only knows the latest value, not the one from back then"]
    answer: 4
    why: "Today the customer has 312 payments. At the time of the fraud in March there were 4. If you train with 312, you train on something that never existed."
  - q: "A company has an online and an offline store. Data science fills one with SQL, the backend fills the other with Java. What's missing?"
    options: ["A faster cache", "A shared definition", "A third store for backups", "Nothing, that's how it's meant to be"]
    answer: 2
    why: "Two calculations stay two calculations, no matter how good the stores are."
:::

## The model that could see the future

The next model reaches **99.4%** in the test. Someone is already preparing the presentation. In production: 58%.

The training table was built like this: take each payment and attach the customer's features. But **which** ones? The query simply took the values of the same day.

:::compare
title: Payment on 14 March at 10:00, later reported as fraud
tabs:
  - label: Wrong
    text: |
      ```sql
      JOIN features f
        ON f.customer = p.customer
       AND f.day = p.day
      ```

      The value for 14 March is computed **in the evening**. By then the account had already been blocked, and there had been 30 failed attempts.

      The model learns: "30 failed attempts mean fraud." At 10 in the morning, they didn't exist yet.
  - label: Right
    text: |
      ```sql
      ASOF JOIN features f
        ON f.customer = p.customer
       AND f.available_at <= p.time
      ```

      Take the **last value that was available before the payment**. So the one from the evening of 13 March.

      This is called a **point-in-time join**.
:::

Look closely at `available_at`. What counts isn't when something **happened**, but when the system **knew** it. If the daily job finishes at 3 in the morning, the value for the 13th isn't there at midnight.

:::order
prompt: Build one row of training data correctly.
items:
  - "Take a past payment with its exact time"
  - "Look up for each feature the last value available before that time"
  - "Discard values that are older than they could be in production"
  - "Attach the label, which only became known weeks later"
why: "The features come from before, the label from after. If the two mix, the test is worthless."
:::

## The simpler way

There's a trick that avoids many of these problems: **log in production what the model really saw.** Together with each decision, you store the 40 numbers. Later you attach the label.

Then training and production can't differ, because it's the same row. Nor can the future slip in.

It has one disadvantage. If you think up a **new** feature today, there's no history for it. You'd have to log for weeks before you can train with it. That's why large teams do both: log what's there, and calculate back what's new.

:::sort
prompt: Which way fits?
buckets: [A shared library and logging are enough, A feature store is worth it]
items:
  - {text: "One team, one model, features come with the request", into: A shared library and logging are enough, why: "There's nothing to share and nothing to look up in advance."}
  - {text: "Eight teams keep rebuilding \"payments in the last hour\"", into: A feature store is worth it, why: "Finding, sharing and calculating once are exactly its strength."}
  - {text: "A forecast is computed once a night for everyone", into: A shared library and logging are enough, why: "Training and use read the same tables with the same code. The online store would have no work."}
  - {text: "Features have to be a few seconds old, and also go back two years for training", into: A feature store is worth it, why: "Stream and history from one definition is difficult to build yourself."}
:::

:::note
kind: tip
title: The test that finds almost everything
text: "Once a day, take 1,000 live requests, recompute their features with the training code and compare. Set an alarm if more than 1% of the values in a column differ. It's one afternoon's work and replaces weeks of searching."
:::

:::video
youtube_id: DESBDukN9gw
title: "What is a Feature Store for Machine Learning?"
channel: Hopsworks
minutes: 4
why: "Short overview from a provider. Notice how much of it is about organisation and not technology."
:::

:::think
prompt: |
  A delivery service predicts the arrival time. The feature "average cooking time of this restaurant today" is computed every 10 minutes. In training, a colleague uses the average of the whole day. Offline, the model is off by 3.1 minutes on average, online by 5.4. Explain it, and suggest a repair.
answer: |
  The average for the whole day also contains orders that came **after** the one being predicted. On an evening when the kitchen collapses at 8 p.m., the training knows this at 6 p.m. already. That's the future.

  On top of that there's an age difference: online the value may be up to 10 minutes old, plus the time the job takes. In training, it's perfectly fresh.

  **Repair:** store the values with the time they were published, every 10 minutes, and don't overwrite any. When building the training data, take the last value **available before the order**.

  If this history doesn't exist: recompute it from the raw orders, with only the orders finished before each time, and the same 10-minute rhythm. In parallel, start logging the features with each prediction today.

  **Expect** the offline error to rise, to around 5 minutes. That's the number you can finally believe, and improve on.
:::
