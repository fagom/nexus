---
title: Embeddings, or meaning as a place
level: intermediate
minutes: 14
summary: "Turn words, products and people into points on a map, so that similar things lie close together. How the map comes about, and where it leads you astray."
outcomes:
  - Explain why comparing letters misses the meaning
  - Compute the similarity of two vectors
  - Describe how a model learns the map from pairs
  - Name cases in which embeddings are the wrong tool
key_points:
  - An embedding is a list of numbers that acts as coordinates for meaning.
  - The map comes from pairs. What belongs together is pulled closer, everything else is pushed apart.
  - What "similar" means is decided by the pairs you train with.
  - The map can't tell codes, negations and exact numbers apart. Combine it with a word search.
  - Coordinates from two different models can't be compared. A new model means computing everything again.
references:
  - {kind: article, title: "What are embeddings?", url: "https://vickiboykis.com/what_are_embeddings/", source: Vicki Boykis, minutes: 60, why: "A free, thorough book, from counting words to production. Written for engineers."}
  - {kind: article, title: "The Illustrated Word2vec", url: "https://jalammar.github.io/illustrated-word2vec/", source: Jay Alammar, minutes: 20, why: "Shows in pictures how pairs and counterexamples turn into the map."}
  - {kind: docs, title: "Sentence Transformers", url: "https://sbert.net/", source: SBERT, minutes: 15, why: "The most widely used library for text embeddings, with models and training examples."}
  - {kind: course, title: "Machine Learning Crash Course: Embeddings", url: "https://developers.google.com/machine-learning/crash-course/embeddings", source: Google, minutes: 20, why: "Short lessons with exercises, including recommendations."}
  - {kind: paper, title: "Efficient Estimation of Word Representations in Vector Space", url: "https://arxiv.org/abs/1301.3781", source: Google, minutes: 25, why: "The word2vec paper from 2013, which made the idea popular."}
interview:
  - q: How are embeddings for products in a shop learned?
    level: intermediate
    a: "From behaviour. Products that people look at in the same visit, or a search and the product bought after it, are positive pairs. As negatives I take other products from the same batch, and a few hard ones that look similar but weren't chosen. A contrastive loss pulls the pairs together. Very popular products appear as negatives too often in the batch, so I correct for that. For new products without behaviour I also feed in title, category and picture."
  - q: Your semantic search is good, but fails on part numbers. What do you do?
    level: intermediate
    a: "That's to be expected, because two part numbers that differ in one digit look nearly the same to the model. I'd run a keyword search such as BM25 next to the vector search and merge the two lists, for example with reciprocal rank fusion. A reranker can put the best 50 in order. For something that's clearly a part number, I could also look it up directly in the database."
---
Eleven at night. A man has to pay his electricity bill and types into his bank's help centre: "I can't log in."

He gets "Logging in from a new country" and "Closing a login-linked card". He calls the hotline and waits for 25 minutes.

The right article exists. It's called **"Resetting your password"**. It and his question don't share a single word.

## Coordinates for meaning

The location of a city can be given as two numbers. After that, a question about the world becomes arithmetic. Is Bengaluru closer to Chennai or to Delhi? Compute two distances. You don't have to know anything about India.

An **embedding** does the same for meaning. Every text gets coordinates, so that **texts with a similar meaning lie close together**. Not two numbers, though, but usually several hundred to a few thousand.

:::diagram
title: A tiny section of the map
nodes:
  a: note 0,0 I can't log in
  b: doc 4.4,0.6 Resetting your password
  c: doc 1.6,2.2 Account locked
  d: doc 9.6,3 Fees for transfers abroad
  e: doc 10.6,1.2 Exchange rates
links: ["a <-> b: close", "a <-> d: far"]
hot: [a, b]
caption: "Drawn with two dimensions. What the individual axes mean, nobody knows. Only the distances matter."
:::

## How close is close?

Picture each vector as an arrow from the centre. Two arrows that point **in the same direction** mean something similar. The angle between them is the measure, and it's called **cosine similarity**: 1 means the same direction, 0 means nothing in common.

You can work it out by hand:

```text
"can't log in"        a = [0.6, 0.8]
"reset password"      b = [0.8, 0.6]
"transfer fees"       c = [0.8, −0.6]

a·b = 0.6×0.8 + 0.8×0.6    = 0.96   very similar
a·c = 0.6×0.8 + 0.8×(−0.6) = 0.00   nothing in common
```

All three arrows have length 1. Then it's enough to multiply in pairs and add up (the *dot product*). That's why vectors are usually brought to length 1 before they're stored.

:::quiz
questions:
  - q: "Two texts have a similarity of 0.82. Is that a lot?"
    options: ["Yes, always", "It depends on the model. You have to compare with other pairs from the same model", "No, everything below 0.9 is unrelated", "Only if both texts are the same length"]
    answer: 2
    why: "With some models even unrelated texts are at 0.7. So don't copy a limit from the internet. Look at 100 pairs from your own data."
  - q: "What does the third number in an embedding mean?"
    options: ["The length of the text", "The topic", "Usually nothing that a person could name", "The language"]
    answer: 3
    why: "The axes come about by themselves during training. The meaning is in the position as a whole, not in a single number."
:::

## Where does the map come from?

Nobody assigns the coordinates. They're learned, from **pairs that belong together**.

:::slides
title: Pull together, push apart
nodes:
  q: note 0,1.5 Question | "can't log in"
  p: doc 5.6,0 The right answer | "reset password"
  n: doc 5.6,3 Other answers | from the same batch
  m: embedder 11,1.5 Model
frames:
  - title: "At the start, chance"
    text: "The model gives every text some random position. Everything lies all over the place."
    links: ["q -> m", "p -> m", "n -> m"]
  - title: "Pull"
    text: "From the logs we know that people who asked this found help in that article. So the two are a **pair**, and their positions are pulled together a little."
    links: ["q <-> p: closer!"]
    hot: [q, p]
  - title: "Push"
    text: "If there were only pulling, everything would end up in the same place. So the other articles in the batch serve as **counterexamples** and are pushed away."
    links: ["q <-> n: further away!"]
    hot: [q, n]
  - title: "Millions of times"
    text: "After many millions of pairs, something surprising happens. Texts that never appeared as a pair also lie in the right place, because they're similar to others."
    links: ["m ..> q", "m ..> p", "m ..> n"]
    hot: [m]
:::

This is called **contrastive learning**. The decisive point is easily overlooked: **the pairs decide what "similar" means.**

:::compare
title: The same product, three different maps
tabs:
  - label: Pairs from descriptions
    text: |
      "Tent" lies next to "tarp". They're described with similar words.

      Good for **"show me something similar"**.
  - label: Pairs from purchases
    text: |
      "Tent" lies next to "sleeping bag" and "camping stove". They're bought together.

      Good for **"this goes with it"**.
  - label: Pairs from clicks
    text: |
      "Tent" lies next to the tent people switched to afterwards.

      Good for **"others also looked at"**. But the map also learns what was at the top of the page.
:::

So embeddings aren't just for text. Give people and films positions on the same map, and a recommendation is simply: "What's near this person?" Most large feeds begin with exactly that.

## Searching with it

Two programs are enough. The first runs once: compute a position for every article and store it. The second runs with every search: compute a position for the question, take the nearest ones.

With 3,000 articles you simply compare with all of them. It takes less than a millisecond. With 100 million, you need an **index** that only looks in the right neighbourhood. It's far faster and now and then misses something.

:::order
prompt: A user searches. What happens in what order?
items:
  - "The question is turned into a vector with the same model as the articles"
  - "The index returns the 50 nearest articles"
  - "A more exact model puts these 50 in order"
  - "The user sees the best five"
why: "First roughly and quickly, then exactly and with few. You'll meet this pattern in nearly every search and every feed."
:::

## Where the map leads you astray

The new search goes down well. Then somebody writes: "I searched for error **E4013** and got the article about **E4031**. Now my card is blocked."

To the model, the two are nearly the same: short codes that appear in similar sentences. To the customer, they're two worlds.

:::sort
prompt: Is the map any use here?
buckets: [Good for embeddings, Better done differently]
items:
  - {text: "\"My parcel hasn't come\" should find \"Delayed delivery\"", into: Good for embeddings, why: "Different words, same meaning. That's what the map is made for."}
  - {text: "Look up order number 88-4410-2", into: Better done differently, why: "Exact match. The database does that."}
  - {text: "\"Hotels **without** a pool\"", into: Better done differently, why: "With and without a pool lie close together, because both are about pools. A filter is more reliable."}
  - {text: "Find support tickets that describe the same problem", into: Good for embeddings, why: "People describe the same fault in very different words."}
  - {text: "Flats under €900", into: Better done differently, why: "The map has no exact feeling for numbers. That's a filter too."}
:::

In practice, you therefore combine the two: a **word search** for names, codes and rare terms, and **embeddings** for meaning. Together they're better than either alone.

:::note
kind: warning
title: Changing models means moving house
text: "Every model draws its own map. Position 12.9 on one means something quite different on another. If you change the model, you have to **compute all vectors again**, and until then keep both indexes running side by side. So note down with each vector which model it came from."
:::

:::video
youtube_id: viZrOnJclY0
title: "Word Embedding and Word2Vec, Clearly Explained!!!"
channel: StatQuest with Josh Starmer
minutes: 16
why: "Builds embeddings with a tiny network that predicts the next word. After that you see that there's no magic in it."
:::

:::think
prompt: |
  A job portal wants to suggest suitable jobs to people. The first attempt uses a finished text model: it embeds the CV and the job advert and takes the nearest ones. A nurse mostly gets shown… other nurses' CVs in advert form, for jobs 800 km away. What's wrong, and what would you do?
answer: |
  Three things are mixed up.

  **The map measures the wrong similarity.** The finished model knows "similar text", not "suitable job". Better pairs come from the portal itself: CV and the advert someone applied for, or better still, was invited to interview for. With them you train the model further.

  **Place, working hours and permits are conditions, not similarities.** They belong in a filter. The map has no idea of 800 km.

  **CVs and adverts are different kinds of text.** So give each side its own encoder, both drawing on the same map. That's called *two-tower*, and there's a lesson on it later.

  And one warning: applications contain old habits. If women were rarely invited for a certain job, the map learns that too. So measure the suggestions separately by group before it goes live.
:::
