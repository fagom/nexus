---
title: Models that are nearly all table
level: staff
minutes: 14
summary: "Half a terabyte of weights, and only a few thousand of them are needed per example. How to split up huge embedding tables, learn all the time and still not learn rubbish."
outcomes:
  - Explain why recommendation models are large in a different way from language models
  - Distribute tables and deal with heavily used rows
  - Train continuously in the order of time
  - Bring changes to the serving machines in minutes, safely
key_points:
  - The model consists of rows for users and items. Of these, each example touches a handful.
  - The table is split, the small network copied.
  - A few IDs cause most of the traffic. Keep them close by.
  - An ID gets a row only once it has turned up several times, and loses it again when nobody needs it.
  - Whoever learns within minutes also learns mistakes within minutes. So brakes and a way back.
references:
  - {kind: paper, title: "Monolith: Real Time Recommendation System With Collisionless Embedding Table", url: "https://arxiv.org/abs/2209.07663", source: ByteDance, minutes: 30, why: "Tables without collisions, rows that expire, and training that goes on while the system is running."}
  - {kind: paper, title: "Deep Learning Recommendation Model for Personalization and Recommendation Systems", url: "https://arxiv.org/abs/1906.00091", source: Meta, minutes: 30, why: "DLRM. The usual structure of tables and a small network, with the splitting into both kinds of parallelism."}
  - {kind: code, title: "DLRM", url: "https://github.com/facebookresearch/dlrm", source: Meta, minutes: 15, why: "The open implementation of it."}
  - {kind: article, title: "Real-time machine learning: challenges and solutions", url: "https://huyenchip.com/2022/01/02/real-time-machine-learning-challenges-and-solutions.html", source: Chip Huyen, minutes: 35, why: "When continuous learning is worth it, and what stages lead there."}
interview:
  - q: Why don't you distribute such a model the way you distribute a language model?
    level: staff
    a: "Because the weights are distributed differently. In a language model, every example uses all weights, and computing is the bottleneck. Here almost everything lies in tables, and each example needs only a few rows. So memory and random access are the bottleneck. I split the tables over the machines, row by row or table by table, and copy the small dense network everywhere. Per step, rows are fetched and gradients sent back only for the IDs in the batch."
  - q: The team wants to update the model every five minutes. What do you need for that to be safe?
    level: staff
    a: "Checks before and behind. Before training, I check the stream, whether event rates and the share of positives are within the usual range, and stop if not. Behind it, I compare predictions on a fixed set and on the last few minutes with the live model. The changes are versioned, so I can put back the state of an hour ago. The dense network I update more rarely, because it affects everyone. And above it all stands an alarm on the average prediction, because that jumps first when something goes wrong."
---
Harsh is new in the team of a music app. The model predicts whether someone will listen to a song to the end. Harsh reads the code: three layers, 512 neurons each. **It'd run on a laptop.**

Then Harsh looks at the size of the file. **512 gigabytes.**

Where's all that?

## Nearly everything is a table

A neural network can't calculate with "user 77120" or "song 4418". So each ID has a row in a large table: its vector. These vectors are learned, like all weights.

```text
users   100 million × 128 numbers × 4 bytes =  51 GB
songs    50 million × 256 numbers × 4 bytes =  51 GB
user × artist, device, city, …  about 800 million rows   = 410 GB
the network behind it                                    =   0.004 GB
```

:::diagram
title: A small brain with a huge address book
nodes:
  i: doc 0,1.5 IDs | user, song, city
  t: db 5,1.5 Tables | 512 GB, 99.99%
  n: model 10,1.5 Network | 4 MB
  p: panel 15,1.5 0.73
links: ["i ~> t: 40 rows", "t ~> n: 40 vectors", "n ~> p"]
hot: [t]
caption: "Out of a billion rows, one example touches about 40. In a language model it would be all the weights."
:::

That's the decisive difference from language models. There, computing is the bottleneck. Here it's **looking up**.

:::sort
prompt: Language model or recommendation model?
buckets: [Language model, Recommendation model]
items:
  - {text: "Each example uses all weights", into: Language model, why: "Every token runs through every layer."}
  - {text: "Each example uses a tiny part of the weights", into: Recommendation model, why: "Only the rows of the IDs that occur."}
  - {text: "Tomorrow there'll be new weights, because new songs come out", into: Recommendation model, why: "The table grows with the catalogue."}
  - {text: "The GPUs calculate, memory access is secondary", into: Language model, why: "Large multiplications of tables, one after the other."}
:::

## Splitting the address book

The usual way (copy everything to every GPU) needs 512 GB on each. That doesn't work. The solution follows from the picture: **split the tables, copy the network.**

:::slides
title: One training step
nodes:
  b: dataset 0,1.5 Batch | 8,000 examples
  s1: db 5,0 Part 1 of the tables
  s2: db 5,3 Part 2 of the tables
  w: gpu 10.4,1.5 Network | copied everywhere
frames:
  - title: "Which rows?"
    text: "Collect all IDs in the batch. 8,000 examples × 40 = 320,000 lookups. Because of repetitions, perhaps 90,000 **different** ones are left."
    links: ["b -> s1: these IDs", "b -> s2: and these"]
  - title: "Fetch"
    text: "Each machine looks up the rows that lie with it and sends them to where they're needed."
    links: ["s1 ~> w", "s2 ~> w"]
    hot: [s1, s2]
  - title: "Calculate"
    text: "The small network calculates the prediction, loss and gradients. That's quick."
    links: ["s1 -> w", "s2 -> w"]
    hot: [w]
  - title: "Send back"
    text: "The rows' gradients go back to their machine, and only those rows change. The network's gradients are averaged over everyone, as usual."
    links: ["w ~> s1: only these rows", "w ~> s2: only these rows"]
    hot: [s1, s2]
:::

## Everybody hears the same thing

It runs, but the GPUs are only 30% busy. The profile shows why: machine 5 gets **eleven times as many** requests as the others. On it lies the row of the country's most popular singer. It occurs in almost every batch.

Wherever people make choices, it's like this. A few items make up most of it, and a long tail makes up the rest.

:::cards
title: Four remedies for unequal load
items:
  - {front: "Remove duplicates in the batch", back: "Fetch the singer's row **once** per batch and not 700 times. Costs nothing, brings the most. Always do this first."}
  - {front: "Keep popular rows on every GPU", back: "The top 100,000 rows are often half of the lookups. As a copy on each GPU, they need only a few megabytes."}
  - {front: "Spread by hash", back: "So that not all songs by one artist are on one machine because they have neighbouring numbers."}
  - {front: "Memory in stages", back: "Popular ones in GPU memory, medium ones in main memory, rare ones on SSD. Fetch what the next batch needs while the current one is still calculating."}
:::

:::quiz
questions:
  - q: "Why isn't it enough to add more machines when machine 5 is overloaded?"
    options: ["More machines are too expensive", "The network gets slower", "One row lies on one machine, and with 100 machines all the requests for it still go to one", "It would be enough"]
    answer: 3
    why: "Splitting helps against a lot of data, but not against one single hot row. That one you have to copy."
  - q: "Why are only a few rows sent back?"
    options: ["Only rows that occurred in the batch have a gradient at all", "To save storage", "The rest is sent at night", "Because of data protection"]
    answer: 1
    why: "A song that nobody heard in this batch hasn't taught us anything either."
:::

## Yesterday's hit

The model is retrained on Sundays. On Friday a film comes out, and one song from it is played 40 million times by the evening. **For the model it doesn't exist until Sunday.**

So train continuously, in the order in which things happen. That solves the Friday, and brings two new questions.

**When is the label there?** Someone starts a song. Was it listened to until the end? You know that after four minutes. If you wait for an hour, everything's clear and the model is an hour behind. If you don't wait, many still look like "not finished". Usual: wait for a few minutes, count what's open as "no", and add a correcting example if the "yes" comes later.

**Does the model forget?** Whoever only learns from the last few minutes believes at 3 a.m. that everybody likes sleep music. So mix in older examples and keep the time of day as a feature.

## Not every ID gets a row

After half a year, 512 GB have become 1.4 TB. Harsh takes a look: 70% of the new rows are IDs that turned up **exactly once**. Test accounts, one-time visitors, typing mistakes.

:::compare
title: Who gets a place?
tabs:
  - label: Only from the fifth time
    text: |
      Count roughly how often an ID has occurred (a *count-min sketch* needs little memory for that). Until then it uses a shared row "unknown".

      From one occurrence, nothing can be learned anyway.
  - label: Goes after a while
    text: |
      Whoever hasn't turned up for 60 days loses the row. If they come back, they start again as new.

      Important as well when people **delete their account**. Their row has to go too, and that belongs in the design from the start.
  - label: Several share
    text: |
      Hash the ID to one of 10 million places. Fixed size, no growth.

      The catch: two strangers get the same vector and disturb each other. For rare IDs acceptable, for the most popular singer not. That's why some give the frequent ones a row of their own and let the rare ones share.
:::

## The model lives in two places

At 9:20 on Friday, training has learned a good row for the film song. **The servers that answer the app are running a copy from 3 a.m.**

Copying 512 GB every five minutes doesn't work. But only a small part has changed:

> Every few minutes: send only the rows that have **changed** since the last time. A few hundred megabytes.
> A few times a day: the dense network.
> Once a day: the whole, in case something got lost on the way.

The dense network comes more rarely because it affects *all* predictions. A wrong row harms one song. A wrong network harms everyone.

## The night nobody liked music

At 1:40 a.m., a version of the Android app goes out with a mistake: the event "listened to the end" is no longer sent.

For the training, it looks like this: people start songs, and **nobody finishes a single one**. It learns that diligently. At 2:30, the model considers all music bad. At 3:00 it recommends practically at random.

Nobody made a mistake in the model. **Whoever learns fast also learns wrong things fast.**

:::order
prompt: Which brakes catch this, from first to last?
items:
  - "Check the stream: is the share of finished songs within the usual range? Otherwise stop training"
  - "Compare the new state with the live one on a fixed set of examples"
  - "Send changes to 1% of the servers first"
  - "Watch the average prediction, and trigger an alarm if it jumps"
  - "Go back to the last good state, and skip the broken period in the stream"
why: "The first brake is the cheapest and would have been enough. The last one you need in any case, because it won't have been the last idea reality has."
:::

:::video
youtube_id: r9J3UZmddC4
title: "Using DLRM | Building Recommender Systems with PyTorch"
channel: PyTorch Foundation
minutes: 37
why: "The people behind DLRM explain the structure of tables and network and how it's split over devices."
:::

:::think
prompt: |
  Your model has a table for 200 million users with 64 numbers of 4 bytes each. Of these, 30 million are active each month. The servers hold everything in main memory, and that's expensive. What do you suggest, and what do you have to watch out for?
answer: |
  The table is 200 million × 64 × 4 = **51 GB**. For the 30 million active ones, it's **7.7 GB**.

  **First: let inactive ones expire.** Whoever hasn't been there for 90 days gets the shared "new" row or, better, one by country and language. Check beforehand how much worse predictions for returning people get, and how many there are per day. If they matter to the business (winning people back!), keep their rows on an SSD and load them when they sign in. That takes a millisecond, once.

  **Second: smaller numbers.** For answering, 1 byte per number is often enough. With that, 7.7 GB become about 2 GB. Training goes on with 4 bytes. Measure whether the calibration still holds.

  **Watch out:** both change the predictions, so test one after the other in an experiment. And the training has to use the **same rule** for "expired" as the servers. Otherwise it learns with rows that no longer exist live, and there it is again, the difference between training and use.
:::
