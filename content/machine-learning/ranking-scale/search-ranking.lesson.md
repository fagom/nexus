---
title: Learning to rank search results
level: staff
minutes: 14
summary: "Someone types \"pressure cooker 3 litre induction\" and looks at six of 40 million products. How words, meaning and clicks become an order, and why clicks lie."
outcomes:
  - Lay out a search from the query to the ordered page
  - Decide when words help and when meaning does
  - Obtain labels from clicks without falling for position
  - Compute NDCG and judge a new ranking fairly
key_points:
  - Whoever searches has said what they want. Fitting that comes before personal taste.
  - Words find names and numbers, embeddings find what's meant. Use both.
  - A click says "at the top and tempting", not "right". Correct it, and add judgements by people.
  - Rare queries make up a large share, and there are no clicks for them.
  - Log every stage. Otherwise "why isn't my product there?" can't be answered.
references:
  - {kind: paper, title: "From RankNet to LambdaRank to LambdaMART: An Overview", url: "https://www.microsoft.com/en-us/research/publication/from-ranknet-to-lambdarank-to-lambdamart-an-overview/", source: Microsoft, minutes: 35, why: "How to train directly for a good order. LambdaMART is still the strong standard for tables of features."}
  - {kind: paper, title: "Unbiased Learning-to-Rank with Biased Feedback", url: "https://arxiv.org/abs/1608.04468", source: Cornell, minutes: 35, why: "The basis for weighting clicks by their probability of being seen."}
  - {kind: docs, title: "Elasticsearch Learning to Rank", url: "https://elasticsearch-learning-to-rank.readthedocs.io/en/latest/", source: OpenSource Connections, minutes: 20, why: "Shows the steps in practice, from judgement lists to the model in the search engine."}
  - {kind: article, title: "Discounted cumulative gain", url: "https://en.wikipedia.org/wiki/Discounted_cumulative_gain", source: Wikipedia, minutes: 8, why: "The formula with a worked example."}
interview:
  - q: Pointwise, pairwise or listwise. What's the difference?
    level: advanced
    a: "Pointwise predicts a grade for each document on its own. Simple, but it wastes effort on absolute values, although only the order counts. Pairwise learns for two documents which one belongs further up. Listwise pays attention to the whole list and gives more weight to swaps near the top. LambdaMART compares pairs and weights each pair by how much NDCG would change. That's usually my first choice with engineered features."
  - q: How do you handle queries that have never been seen before?
    level: advanced
    a: "I mustn't rely on features such as this query's click rate, because they're empty. So I use features that generalise, such as text match, embedding similarity, how good the product is overall, and the predicted category. A model trained on many queries can do that for new ones. I evaluate head and tail separately, because the average is dominated by the frequent ones. And for the tail I use judgements by people or by a language model that's been checked against people."
---
Sunita's pressure cooker gave up this morning. On the bus they type:

> pressure cooker 3 litre induction

The shop has 40 million products. In 200 milliseconds, ten should be there in the right order. Sunita will look at about six.

A search differs from a feed in one thing: **they've said what they want.** Sunita may love red pots. If the red one doesn't work on an induction hob, it's wrong.

:::slides
title: From the query to the page
nodes:
  q: user 0,1.5 Query
  u: agent 3.8,1.5 Understand
  w: search 8,0 Words
  m: vectordb 8,3 Meaning
  r: model 12.2,1.5 Rank | in 2 stages
  p: panel 16,1.5 10 results
frames:
  - title: "Understand"
    text: "Correct typing mistakes, \"3 ltr\" = \"3 litre\", and recognise: category pressure cooker, size 3 l, suitable for induction. The last one becomes a **filter**, not a wish."
    links: ["q ~> u"]
    hot: [u]
  - title: "Fetch"
    text: "Word search and embeddings each supply a thousand candidates. Together about 2,000, in 30 ms."
    links: ["u ~> w", "u ~> m"]
    hot: [w, m]
  - title: "Rank"
    text: "A light model takes 2,000 down to 200. A strong one puts these in order, with 300 features each."
    links: ["w ~> r", "m ~> r"]
    hot: [r]
  - title: "Page"
    text: "Remove sold-out ones, combine variants of the same pot, and there it is."
    links: ["r ~> p"]
    hot: [p]
:::

## Words and meaning

Rafiq has just moved here and has fallen in love with idlis. What's the thing for making them called? They type: `thing to make idli`.

The shop has 900 **idli steamers**. The word search finds zero, because "thing" isn't in any of them.

:::compare
title: Two searches with opposite weaknesses
tabs:
  - label: Words (BM25)
    text: |
      Counts matching words, and rare ones count more.

      **Strong with:** `iphone 17 pro`, `HMT-4410`, brands, sizes.
      **Blind to:** other words for the same thing.
  - label: Meaning (embeddings)
    text: |
      Compares positions on a map.

      **Strong with:** `thing to make idli`, `gift for a grandfather`.
      **Blind to:** exact numbers. For it, 3 litres and 5 litres are neighbours.
  - label: Both
    text: |
      Run them side by side and merge. **Reciprocal rank fusion** is enough to start: each result gets `1 / (60 + rank)` from each list, then add up.

      Whatever's near the top in both wins. You don't have to make the two scores comparable.
:::

:::quiz
questions:
  - q: "Someone searches for a part number. The embedding search has a very similar one at the top. What do you do?"
    options: ["Trust the embedding search", "Show both and let people choose", "Recognise the pattern and look for an exact match first", "Return nothing"]
    answer: 3
    why: "\"Very similar\" is worthless with a part number. The customer needs exactly this gasket."
  - q: "Why is 'suitable for induction' a filter and not just a feature in the ranking?"
    options: ["Filters are easier to build", "Because the model can't use it", "To save computing time", "Because an unsuitable pot is wrong, no matter how good and cheap it is"]
    answer: 4
    why: "A deduction can be made up for by other advantages. A requirement can't. But only filter when you're sure about the interpretation."
:::

## Clicks lie

The ranking model needs labels: for this query, this product was right. The logs are full of clicks, millions, free of charge. So train with them.

Six months later, someone notices a mediocre pot that's always at position 1. It got there by chance at some point. **There it was clicked, because it was there.** The model read that as proof.

People look from top to bottom and stop at some point. A click needs two things: **it was seen** and **it appealed**.

```text
P(click) = P(seen | position) × P(appeals | product)
```

If you know the first part, you can work out the second. If only 20% of people look at position 5, each click there counts as **five**. How do you find out the 20%? Let a small share of people see neighbouring results swapped at random, and compare.

And even a corrected click only says "appealed". A better sign: **bought, and not returned**. Fewer in number, but true.

:::sort
prompt: How trustworthy is this label?
buckets: [Strong sign, Weak sign]
items:
  - {text: "Bought and kept", into: Strong sign, why: "The person got what they were looking for."}
  - {text: "Clicked at position 1", into: Weak sign, why: "It would perhaps have been clicked at that place anyway."}
  - {text: "Clicked, back after 3 seconds, clicked the next one", into: Strong sign, why: "Strongly negative for the first: looked promising and wasn't."}
  - {text: "Not clicked at position 9", into: Weak sign, why: "Probably nobody saw it at all."}
  - {text: "Rated \"fits perfectly\" by trained raters", into: Strong sign, why: "Expensive and few, but independent of position."}
:::

## Most queries are rare

Sort a day by frequency. `iphone 17` 412,000 times, a few hundred more very common ones, and then an **endless tail** of queries that turn up once. `cooker gasket for 7 litre old model` nobody has ever typed before.

For the head you know everything from clicks. For the tail, nothing. **Whoever only looks at the average optimises the head and doesn't notice the tail.** So evaluate the two separately, and give the model features that also work without history: how well does the text fit, does the category match, is the product good in general?

A language model can help here, best **beforehand and offline**: it judges a few hundred thousand pairs of query and product, and a small fast model learns from that. First check on a few hundred cases whether it judges as your people do.

## "It feels better"

A data scientist tries six searches in front of the team. All six look better. Should that replace what answers 60 million searches a day?

You need a number that rewards **good things at the top**: NDCG. Every result has a grade (3 = perfect, 0 = wrong), and further down it counts less.

:::diagram
title: "NDCG for three results, by hand"
nodes:
  a: doc 0,0 Place 1 | grade 1, weight 1.00
  b: doc 0,1.5 Place 2 | grade 3, weight 0.63
  c: doc 0,3 Place 3 | grade 2, weight 0.50
  d: panel 6.4,1.5 Ours | 1 + 1.89 + 1 = 3.89
  e: panel 12.2,1.5 Ideal | 3 + 1.26 + 0.5 = 4.76
links: ["a -> d", "b -> d", "c -> d", "d -> e: 3.89 ÷ 4.76 = 0.82"]
hot: [d]
caption: "The weight is 1 ÷ log₂(place + 1). The ideal list puts grades 3, 2, 1 in this order. (Simple variant. Many use 2^grade − 1 in place of the grade.)"
:::

Take a few thousand queries, drawn from head **and** tail, compute NDCG for old and new, and let only the better one go into the experiment. For search there's a trick that needs far fewer people: **interleaving**. Everyone gets a mixture of both lists, and you count which side the chosen results come from.

:::order
prompt: "\"Why isn't our new pot showing up?\" Go through the stages."
items:
  - "Is the product in the index, with the right data?"
  - "How was the query understood, and has a filter thrown it out?"
  - "Was it among the 2,000 candidates?"
  - "Which place did the light model give it, and which one the strong one?"
  - "Did a rule remove it at the end?"
why: "If each stage logs what it took and what it threw out, this takes two minutes. Often the answer is that the field \"induction: yes\" was missing. That isn't a problem of the model."
:::

:::video
youtube_id: YroewVVp7SM
title: "Learning to Rank - The ML Problem You've Probably Never Heard Of"
channel: ritvikmath
minutes: 6
why: "Explains briefly why ordering is a different task from predicting."
:::

:::think
prompt: |
  In your shop, 12% of searches end with zero results. The team wants to build a new ranking model. What do you suggest first, and how would you measure success?
answer: |
  A ranking model can't put in order what isn't there. **Zero results are a problem of understanding and fetching.**

  **First, have a look:** take 200 of these queries at random and sort them by cause. The usual suspects: typing mistakes, other languages or spellings, filters that are too strict ("3 litre" but the product has 2.9), everyday words for a specialist thing, and things the shop simply doesn't have.

  **Then, by frequency:** spelling correction, embedding search in addition, relax filters step by step ("no 3 litre, here are 3.5"). For things you don't have, say so honestly and pass the list on to purchasing. That's valuable.

  **Measure:** the share of searches after which something is **clicked and bought**, for this group. Not just the share with zero results. You could easily bring that down to zero by always showing something unsuitable, and nobody would be helped.
:::
