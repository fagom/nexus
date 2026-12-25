---
title: Recommendations in several stages
level: advanced
minutes: 14
summary: "Five million songs, twenty places, 100 milliseconds. How a funnel solves this, and why the twenty best songs still make a bad playlist."
outcomes:
  - Justify why recommendations are chosen in stages
  - Combine several sources of candidates
  - Combine several goals into one score
  - Name countermeasures for cold start, feedback loops and monotony
key_points:
  - First cheap and generous, then expensive and exact. The funnel makes millions of items affordable.
  - What the first stage misses, no later stage can get back.
  - One predicted number isn't enough. Clicks, listening to the end and skipping are combined, and the weights are a product decision.
  - A list is more than the sum of its places. Variety is created in the last stage.
  - The system learns from what it displayed itself. Without deliberate exploration, it gets narrower and narrower.
references:
  - {kind: article, title: "System Design for Recommendations and Search", url: "https://eugeneyan.com/writing/system-design-for-discovery/", source: Eugene Yan, minutes: 20, why: "The two-by-two of offline/online and retrieval/ranking, with examples from several companies."}
  - {kind: article, title: "Scaling the Instagram Explore recommendations system", url: "https://engineering.fb.com/2023/08/09/ml-applications/scaling-instagram-explore-recommendations-system/", source: Meta, minutes: 15, why: "A real funnel with retrieval, a first stage, a second stage and a final reordering."}
  - {kind: course, title: "Recommendation Systems", url: "https://developers.google.com/machine-learning/recommendation", source: Google, minutes: 60, why: "Basics of collaborative filtering and two-tower models, with exercises."}
  - {kind: code, title: "The X recommendation algorithm", url: "https://github.com/twitter/the-algorithm", source: X, minutes: 20, why: "The README shows how many parts a real feed consists of."}
  - {kind: paper, title: "Deep Neural Networks for YouTube Recommendations", url: "https://static.googleusercontent.com/media/research.google.com/en//pubs/archive/45530.pdf", source: Google, minutes: 30, why: "The 2016 paper that made the split into candidates and ranking popular. Still well worth reading."}
interview:
  - q: Why not simply score all items with the best model?
    level: intermediate
    a: "Because of the arithmetic. Five million songs at 50 microseconds each are 250 seconds per request. So a cheap stage narrows them down to about a thousand, using embeddings and simple sources, and the expensive model scores only those. The price is that a mistake in the first stage can't be repaired. That's why I measure it separately, with recall at 1,000, and use several different sources."
  - q: How do you treat a completely new user?
    level: intermediate
    a: "I use what I have. Country, time, device, where they came from. From that, popular items for people in a similar situation. If it fits the product, I ask for three favourites at the start. In the first sessions I show things that are deliberately different, because each reaction then teaches me a lot. A model that treats the last few actions as a sequence reacts after a few clicks. And I measure new users separately, because the average hides them."
---
Farhan opens a music app on the train at ten to nine. The home screen needs **twenty songs** they'd like to hear now. There are **five million** to choose from. And it should appear in a tenth of a second.

Suppose there's an excellent model that predicts for each song how well it fits. It needs 50 microseconds per song. That sounds fast.

> 5,000,000 × 50 µs = **250 seconds**

Farhan has reached the station by then. So we need a different idea.

## The funnel

Imagine filling a job with 5,000 applications. Nobody interviews all of them. First you skim, then you read, then you talk to a few. **The more expensive the look, the fewer get it.**

:::slides
title: From five million to twenty
nodes:
  a: db 0,1.5 5,000,000 songs
  r: search 4,1.5 Candidates | cheap
  l: model 8,0 Light model
  h: gpu 8,3 Heavy model
  e: guardrail 12.4,1.5 Compose | 20 places
frames:
  - title: "1. Gather candidates"
    text: "Several simple sources each supply a few hundred songs. This stage doesn't have to be exact. **It only mustn't miss the good ones.** 25 ms."
    links: ["a ~> r: 1,000 remain"]
    hot: [r]
  - title: "2. Sort roughly"
    text: "A small model with few features throws out the obviously unsuitable. 10 ms."
    links: ["r ~> l: 1,000", "l ~> h: 400"]
    hot: [l]
  - title: "3. Rank exactly"
    text: "Now the good model with hundreds of features. For 400 songs at once on a GPU, it's affordable. 40 ms."
    links: ["l -> h: 400", "h ~> e: scored"]
    hot: [h]
  - title: "4. Compose"
    text: "Rules and variety turn 400 scored songs into a good list. 5 ms."
    links: ["h -> e"]
    hot: [e]
:::

One property matters more than all the others: **what stage 1 doesn't find is lost.** The best ranking model in the world can't rank a song that never reaches it. So measure each stage separately. For the first, that's recall@1,000: of the songs Farhan later really liked, how many were among the candidates?

## Where do candidates come from?

Not from one clever source, but from several simple ones. Each makes different mistakes.

:::compare
title: Four sources that complement each other
tabs:
  - label: Known
    text: |
      Played often recently, saved, from artists they follow.

      A plain database query. **Surprisingly strong**, because people like to hear again what they like.
  - label: Similar people
    text: |
      "Whoever liked these songs also liked…" (*collaborative filtering*).

      Finds things that nobody could describe. Blind for new songs, because nobody has heard them yet.
  - label: Embeddings
    text: |
      People and songs on the same map, take the nearest 500 (*two-tower*).

      Finds what suits their taste even without a direct connection. There's a lesson on this.
  - label: New and popular
    text: |
      Trending in the city, fresh this week, and a few **deliberately random** ones.

      Seems plain, but it saves the system from only repeating itself.
:::

:::quiz
questions:
  - q: "The recall of the first stage is 60%. The ranking team wants to replace its model with one twice as large. What do you advise?"
    options: ["First improve the candidates, because 40% of the good songs never reach the ranking", "A good idea, better ranking always helps", "Do both at once", "Leave out stage 1"]
    answer: 1
    why: "Even a perfect ranking model has a ceiling of 60% here."
  - q: "Why does a light model come before the heavy one?"
    options: ["Because it's more exact", "So that the heavy one gets only the promising ones, and the time suffices", "To save memory", "So that new songs get a chance"]
    answer: 2
    why: "Simply cutting off after 400 would be chance, because the candidates come from different sources and have no common order."
:::

## What should the model predict?

"Whether Farhan plays the song." If you optimise only that, garish covers and catchy titles win. The song gets started and skipped after eight seconds.

So the model predicts **several things at once**: starts it, listens to the end, saves it, skips it. They're combined into one number:

```text
value = 1 × P(start) + 3 × P(to the end) + 5 × P(save) − 4 × P(skip)
```

The probabilities come from the model. **The weights don't.** They say what the product wants. Whether saving is worth five times as much as starting is no question for the training. It's decided by people, and checked in experiments.

:::sort
prompt: Who decides this?
buckets: [The model learns it, People decide it]
items:
  - {text: "How likely it is that Farhan listens to this song to the end", into: The model learns it, why: "It's in the data, in millions of examples."}
  - {text: "How much a skip counts against a save", into: People decide it, why: "That expresses what the product should be. An experiment then shows the consequences."}
  - {text: "That at most two songs by the same artist appear in a row", into: People decide it, why: "A rule in the last stage."}
  - {text: "Which feature matters more in the morning than in the evening", into: The model learns it, why: "Such connections are exactly what a ranking model is for."}
:::

## The twenty best make a bad list

The ranking is done. Farhan's home screen: six songs by the same singer in a row, with 0.91, 0.90, 0.88…

**Every single prediction is correct.** They'd like each of those songs. But all six together are boring. The model scored each song on its own, and a list is more than the sum of its places.

So the last stage picks one after the other, and each time deducts something for similarity to what's already been chosen. This is also where the hard rules go: nothing blocked, nothing heard an hour ago, a place for something new.

## The system that only listens to itself

The model learns from the logs. The logs contain only what was displayed. What was displayed was chosen by the model. **A circle.**

:::cards
title: Three illnesses of a circle, and the remedy
items:
  - {front: "What's at the top gets played because it's at the top", back: "**Position bias.** Give the model the position as a feature in training, and set it to the same value for all in use. Then it doesn't confuse place with quality."}
  - {front: "New songs have no plays, so they aren't displayed, so they have no plays", back: "**Cold start.** Use content: sound, artist, genre. And reserve a few places in which new songs may collect their first few hundred plays."}
  - {front: "Taste gets narrower and narrower", back: "**Filter bubble.** A few percent of places with something outside the usual. Costs a little today, and shows what they'd also like."}
:::

:::order
prompt: A new song is published. How does it reach the right people?
items:
  - "Compute a position on the map from sound, artist and genre"
  - "Show it to a few people who like similar things, in reserved places"
  - "Watch the first few hundred reactions"
  - "Correct its position with the reactions"
  - "Let it compete normally"
why: "At first the content speaks for it, then increasingly the behaviour. Without the reserved places, it would never get past the first step."
:::

:::video
youtube_id: GncgOIiMII8
title: "Recommendation System Infra Basics 1"
channel: Hello Interview
minutes: 10
why: "The infrastructure behind it in brief: where candidates, features and ranking run."
:::

:::think
prompt: |
  A shop introduces recommendations on the product page. Clicks rise by 18%, sales stay the same. When you have a look, you see: beside a washing machine, other washing machines are recommended, even to people who bought one yesterday. What's going wrong in which stage?
answer: |
  **Goal:** it's optimising for clicks. People like to click on similar washing machines to compare. That doesn't mean they buy more. The label should be purchases or value per visit, at least as part of the combination.

  **Candidates:** the only source seems to be "similar products". Missing is "bought together with it": hoses, detergent, a stand.

  **Situation:** before the purchase, comparing makes sense. **After** it, not at all. So "already bought from this category" belongs in the features, and for things you rarely buy twice, it's a hard rule in the last stage.

  **Measure:** the guardrail was missing that would have noticed it. I'd test sales per visit as the main number, and clicks only as an aid for understanding.
:::
