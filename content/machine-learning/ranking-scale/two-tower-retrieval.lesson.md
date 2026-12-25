---
title: Finding candidates with two towers
level: staff
minutes: 14
summary: "From 200 million videos to 500 in 20 milliseconds. Why person and item get separate networks, what counts as a \"no\", and why model and index must always go out together."
outcomes:
  - Explain why two separate towers make search fast, and what they lose by it
  - Choose counterexamples and correct for popularity
  - Release a new model together with its index
  - Judge offline recall with a healthy suspicion
key_points:
  - The item tower computes beforehand, the user tower computes live. Only a dot product connects them.
  - Popular items turn up as counterexamples too often. Without a correction, the model punishes them.
  - Vectors from two versions don't fit together. So release model and index as one unit.
  - Several generators are better than one, because each has different blind spots.
  - Offline recall only knows what the old system showed. An experiment decides.
references:
  - {kind: paper, title: "Sampling-Bias-Corrected Neural Modeling for Large Corpus Item Recommendations", url: "https://research.google/pubs/sampling-bias-corrected-neural-modeling-for-large-corpus-item-recommendations/", source: Google, minutes: 30, why: "Two towers at YouTube, with the correction for popular videos."}
  - {kind: paper, title: "Embedding-based Retrieval in Facebook Search", url: "https://arxiv.org/abs/2006.11632", source: Meta, minutes: 35, why: "Practical experience, above all with easy and hard counterexamples."}
  - {kind: docs, title: "Faiss wiki", url: "https://github.com/facebookresearch/faiss/wiki", source: Meta, minutes: 20, why: "Which index for how many vectors, with numbers on memory and accuracy."}
  - {kind: docs, title: "Recommending movies: retrieval", url: "https://www.tensorflow.org/recommenders/examples/basic_retrieval", source: TensorFlow, minutes: 25, why: "A small two-tower model that you can run in a notebook."}
interview:
  - q: Why can't the two-tower model use a feature such as "has this user already seen this creator"?
    level: advanced
    a: "Because that feature belongs to the pair. The item tower computes each vector beforehand, without knowing who's asking, and the user tower doesn't know which item it's about to be compared with. They only meet in the dot product. Such cross features therefore belong in the ranking stage, where there are only a few hundred candidates left. In retrieval I can approximate it, for example by putting the last watched creators into the user tower."
  - q: After a deployment, the feed is suddenly nonsense for an hour and then recovers by itself. What do you suspect?
    level: staff
    a: "The new user tower was live, but the index still held vectors from the old item tower. Both have a map of their own, so the nearest neighbours are practically random. As soon as the nightly index build ran, it fitted again. I'd store the model version with each vector and each index, and make the service refuse a mismatched pair. Releases switch both at once, with the old pair still loaded for going back."
---
Divya opens a video app after dinner. After 300 milliseconds there's a feed: a cooking video in Marathi, a scene from a Test match, somebody repairing a motorbike. **It fits.**

The app has **200 million** videos. For choosing the first few hundred there are about 20 milliseconds. Nobody can look at each one in that time.

## The marriage bureau

Imagine a matchmaker with millions of profiles and one client. She could take each profile, put it beside the client and judge the pair. Very exact. It takes a lifetime.

Or she hangs all the profiles on a huge wall map **beforehand**, so that similar people hang near each other. When the client comes, she asks a few questions, puts a pin in the map and takes the nearest five hundred.

That's what **two towers** do: one network for people, one for items. Both draw on the same map.

:::slides
title: Compute beforehand what can be computed beforehand
nodes:
  v: dataset 0,0 200 million videos
  it: embedder 5,0 Item tower
  ix: vectordb 10.4,0 Index
  u: user 0,3 Divya
  ut: embedder 5,3 User tower
  k: queue 10.4,3 500 candidates
frames:
  - title: "Beforehand, at leisure"
    text: "Each video goes once through the item tower and gets a place on the map. That may take hours, and happens in advance."
    links: ["v ~> it", "it ~> ix: one vector each"]
    hot: [it]
  - title: "Live, a single time"
    text: "Divya's last few videos, their language and the time of day go through the user tower. **One** pass, a few milliseconds."
    links: ["u ~> ut", "ut ~> ix: Divya's vector"]
    hot: [ut]
  - title: "The nearest"
    text: "The index only looks in the right neighbourhood and returns the 500 nearest. About 5 to 10 ms, and now and then it misses one."
    links: ["ix ~> k: nearest 500"]
    hot: [ix, k]
:::

The price: the two towers **don't see each other**. A question such as "does she already follow this creator?" concerns the pair, and there's no place for that here. It's the job of the ranking, with only a few hundred left.

:::quiz
questions:
  - q: "What makes two towers so much faster than one network that looks at the pair?"
    options: ["They have fewer weights", "The items' side is computed in advance, so that live only one pass and a search remain", "They run on CPUs", "They only look at popular videos"]
    answer: 2
    why: "The amount of computing live no longer depends on the number of videos."
  - q: "Where does the feature 'this person has skipped this video twice' belong?"
    options: ["In the ranking stage, because it belongs to the pair", "In the item tower", "In the index", "Nowhere"]
    answer: 1
    why: "Neither of the two towers alone can know it."
:::

## What is a "no"?

Training is pull and push: towards videos that Divya watched to the end, away from others. The "yes" examples are in the logs. But the "no"? Divya has never said anything about 199,999,000 videos.

:::compare
title: Three ways to get counterexamples
tabs:
  - label: From the batch
    text: |
      In a batch of 4,096 pairs, for each person the 4,095 videos of **the others** serve as counterexamples. They're already computed, so it costs almost nothing.

      **The catch:** popular videos occur in many pairs, so they're a counterexample especially often. The model learns that popular means bad. The remedy is to deduct from the score how often a video turns up in batches at all (the *logQ correction*).
  - label: By chance
    text: |
      Random videos from the whole stock. Good against surprises, because otherwise the model never sees rare videos.

      **The catch:** too easy. A Finnish gardening video is no challenge for someone who watches cricket.
  - label: Hard ones
    text: |
      Videos that lie nearby and still weren't watched. Those teach the most.

      **The catch:** some of them they'd have liked. Too many hard ones, and the model pushes away what's good. A few percent are enough.
:::

In practice you mix them. Meta reports that hard examples alone gave worse results, and mixed with easy ones better results.

## A quiet Tuesday

The team has a new model, recall up 4%. On Tuesday afternoon it's released. The user tower is on all servers after eight minutes. The index is rebuilt as usual **at night**.

At a quarter past three, Divya's feed is full of Korean chess lessons.

**The new user tower points to a place on a new map. In the index hang vectors from the old one.** Nothing crashed. All numbers looked normal, only the nearest neighbours were random.

:::order
prompt: Release a new two-tower model safely.
items:
  - "Compute all videos with the new item tower"
  - "Build the new index alongside the old one and mark it with the version"
  - "Check samples: new user tower with new index"
  - "Switch both at once, for 1% first"
  - "Keep the old pair until the new one has proved itself"
why: "Model and index are one thing with one version number. The service should refuse to answer if the two don't match. An error is better than nonsense."
:::

New videos are a special case. They must be on the map within minutes, not only at night. So a small second index holds the last few hours and is searched too.

## One source isn't enough

At the weekend, Divya looks for wedding outfits, because their cousin is getting married. For a week, their interests are completely different. One single vector would be an average between cricket and saris, **and near the average there's often nothing they like**.

:::cards
title: Which generator closes which gap?
items:
  - {front: "Two towers", back: "Long-term taste, broadly. Weak for sudden interests and brand-new things."}
  - {front: "Similar to the last one", back: "Take the last few videos watched and fetch neighbours for each one. **Reacts immediately** to the wedding."}
  - {front: "People they follow", back: "A plain list. No model needed, and expected by everyone."}
  - {front: "Fresh and unknown", back: "Joseph uploads a first video ever, his mother making appam. No behaviour, so only content (picture, sound, title). **A few hundred guaranteed displays**, after that the reactions decide."}
:::

Two towers alone can also be extended, by giving each person **several vectors**, one per interest.

## "Recall is up 6%"

An engineer shows a slide: recall@400 from 52% to 58%. Nandini asks: **"Recall of what?"**

Of the videos that people watched. And which ones could they watch? **Those the old model showed.** If the new model finds a wonderful video that the old one never showed, it counts as a mistake.

:::sort
prompt: What can you trust?
buckets: [Says something, Be careful]
items:
  - {text: "Recall fell from 52% to 20%", into: Says something, why: "It's probably broken. For finding catastrophes, the number is good."}
  - {text: "Recall rose by 2 points", into: Be careful, why: "It may just be more similar to the old system."}
  - {text: "Share of candidates that survive the ranking", into: Says something, why: "Shows whether a source supplies something useful. But the ranking has habits of its own."}
  - {text: "A/B test on watch time and return after a week", into: Says something, why: "The only judgement that counts."}
:::

A small share of random places in the feed gives cleaner data. There it isn't the old model that chose, so you can compare new ideas with it.

:::video
youtube_id: o-pZk5R0TZg
title: "Building Scalable Retrieval System with Two-Tower Models"
channel: DataTrek
minutes: 26
why: "Goes from the idea to the loss with counterexamples from the batch, and shows the parts in operation."
:::

:::think
prompt: |
  A shop with 5,000 products wants to build a two-tower model for its home page, because "the large ones do it". What do you say? From what size would your answer change?
answer: |
  With 5,000 products you don't need retrieval. An ordinary ranking model at 20 microseconds per product takes 100 ms for all of them, and with a few simple filters (in stock, category, delivers to this country) it's 500 products in 10 ms. **It may then use pair features too**, which two towers can't. So it's simpler *and* better.

  The number of products isn't the only question. How many purchases are there? With 300 a day, there isn't enough to learn good vectors from.

  **It changes** as soon as assessing everything no longer fits in the time. Roughly from some tens of thousands of candidates after filtering, depending on the model. Then I'd begin with ready-made embeddings from text and pictures plus "bought together", and only train towers of my own when there are millions of interactions.
:::
