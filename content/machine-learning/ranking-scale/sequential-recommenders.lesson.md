---
title: What someone has just done
level: staff
minutes: 14
summary: "Three videos about haleem in four minutes say more than six months of history. How models read actions as a sequence, and which traps are waiting."
outcomes:
  - Explain why a sequence tells you more than a summary
  - Transfer attention from language to actions
  - Choose between a user vector, a ranking feature and generated codes
  - Avoid the peek into the future that makes such models look so good
key_points:
  - The order and the timing carry the intention. Totals lose it.
  - A model that reads actions like words can weigh up what matters for this decision.
  - It's worth nothing if the actions arrive only overnight. Freshness often gains more than architecture.
  - Never use an action to predict something that happened before it.
  - For long histories, keep the last few hundred exactly and compress the rest.
references:
  - {kind: paper, title: "Self-Attentive Sequential Recommendation", url: "https://arxiv.org/abs/1808.09781", source: UC San Diego, minutes: 25, why: "SASRec. The simple transfer of the transformer to sequences of actions, and still a strong baseline."}
  - {kind: paper, title: "TransAct: Transformer-based Realtime User Action Model", url: "https://arxiv.org/abs/2306.00248", source: Pinterest, minutes: 30, why: "Joins fresh actions with a long-term vector, including experience from operation."}
  - {kind: paper, title: "Recommender Systems with Generative Retrieval", url: "https://arxiv.org/abs/2305.05065", source: Google, minutes: 30, why: "TIGER. The next item is generated as a short code instead of being searched for."}
  - {kind: paper, title: "Actions Speak Louder than Words", url: "https://arxiv.org/abs/2402.17152", source: Meta, minutes: 40, why: "Shows that such models get better evenly with size, similar to language models."}
  - {kind: article, title: "Improving Recommendation Systems & Search in the Age of LLMs", url: "https://eugeneyan.com/writing/recsys-llm/", source: Eugene Yan, minutes: 35, why: "An overview of which of these ideas companies really use."}
interview:
  - q: How do you prevent leakage in a sequence model?
    level: advanced
    a: "I build every example from the state just before the decision. That means only events that had reached the system by then, not only those that had happened. In the transformer I use the causal mask, and I don't mix in features that were computed over the whole period. I split by time and test on later days. And I'm suspicious of a hit rate that's far above the previous best, because very often the last event is the target itself, such as the click event before the watch event."
  - q: What's the advantage of generating item codes over searching with a vector?
    level: staff
    a: "There's no table with one vector per item, but a small shared vocabulary of code parts. Similar items share the first parts, so new ones get something useful straight away. And one model takes over retrieval and part of the ranking. The downsides are that generating several candidates with beam search takes longer, it can produce codes that don't exist, and rules such as 'only in stock' are harder to put in. I'd let it run as one additional generator first."
---
Sunday, 6:40 p.m. Aisha's in-laws are coming at eight, and Aisha decides to make haleem. Four minutes, three videos: *haleem in a pressure cooker*, *how much dalia for haleem*, *haleem without a masher*.

What should the app show next? **Everybody knows.** Except for the app: in its summary it says "cricket 41%, comedy 23%, cooking 4%". So it shows cricket.

## A list tells more than a total

:::compare
title: The same person, described in two ways
tabs:
  - label: As a total
    text: |
      `cricket 41%, comedy 23%, cooking 4%, …`

      True for half a year and useless for the next ten minutes. The three haleem videos moved "cooking" from 3.9 to 4.0.
  - label: As a sequence
    text: |
      `cricket (yesterday) → office chair (yesterday) → haleem → dalia → haleem`

      Here you can see **what someone is up to**. And that's what the next step depends on.
:::

You already know a model that reads a sequence and guesses what comes next: the language model. Only here it isn't words but **actions**. Each action becomes a vector, consisting of the item, the kind of action (watched, skipped, saved) and the time.

:::slides
title: Which of these matters?
nodes:
  a: doc 0,0 Cricket | yesterday
  b: doc 0,1.3 Haleem | 8 min ago
  c: doc 0,2.6 Cat falls | 5 min ago
  d: doc 0,3.9 Dalia | 3 min ago
  m: model 6.4,2 Transformer
  o: panel 11.8,2 Next
frames:
  - title: "Take all of it in"
    text: "The last few actions, in order, with time stamps. The cat was the nephew, who briefly had the phone."
    links: ["a -> m", "b -> m", "c -> m", "d -> m"]
  - title: "Weigh up"
    text: "Attention gives each a weight. The two about haleem support each other. The cat stands alone and hardly counts."
    links: ["a -> m: 6%", "b ~> m: 41%", "c -> m: 4%", "d ~> m: 49%"]
    hot: [b, d]
  - title: "Predict"
    text: "Out comes a vector that means something like \"cooking a hearty dish right now, in a hurry\". Nobody defined that."
    links: ["b ~> m", "d ~> m", "m ~> o"]
    hot: [o]
:::

An extension goes one step further: the weighing up depends on **the candidate**. If the model is judging a cricket video, it looks at the cricket part of the history. If it's a recipe, at the haleem part.

## First of all: fresh

Suppose the model is excellent, but the history is updated **at 2 in the morning**. Then on Sunday at 6:44 p.m. it sees Saturday's state. Three haleem videos don't exist for it.

A mediocre model with actions from the last few seconds beats an excellent one with yesterday's. So build this first:

:::order
prompt: From the tap to the next recommendation
items:
  - "The app sends the event when the video ends"
  - "It lands in a stream, such as Kafka"
  - "A small job appends it to this person's list in a fast store"
  - "On the next request, the service reads the last 100 actions"
  - "The model evaluates the sequence"
why: "All together in a few seconds. The model at the end is often the easier part."
:::

:::quiz
questions:
  - q: "Your sequence model only brings +0.3% more watch time. The events arrive every 6 hours. What do you try first?"
    options: ["A model twice as large", "Get the events there within seconds", "More layers and less history", "A longer list"]
    answer: 2
    why: "The advantage lies in the last few minutes, and that's exactly what the model doesn't see at the moment."
  - q: "Why does a person's last action not automatically count the most?"
    options: ["Because it could be a slip or somebody else, and the rest contradicts it", "It does, always", "Because times are imprecise", "Because the model can't use times"]
    answer: 1
    why: "Attention weighs up. The cat clip was fresh, but it fits nothing else."
:::

## What do you do with the vector?

:::cards
title: Three ways to turn it into a recommendation
items:
  - {front: "As a pin on the map", back: "Look for the nearest items, as with two towers. The sequence model **is** then the user tower. Finds what fits right now out of millions."}
  - {front: "As a feature in the ranking", back: "The ranking model gets it alongside its other 900 features. **The safest start**, because nothing else changes."}
  - {front: "As the start of a code", back: "Every item gets a short code, such as `cooking-hearty-17`, learned from its content. The model **writes** the next code, piece by piece, like a language model. Similar items begin the same way, so new ones aren't quite unknown."}
:::

The third way is young and interesting. It does without the huge table with one vector for each of 30 million videos. In return, it can write codes that don't exist, and "only videos allowed in this country" has to be built into the writing. Many begin with it as an additional source.

## 94%

A young engineer trains a sequence model over the weekend. On Monday they're delighted: **it guesses the next video among ten in 94% of cases.** The best value so far was 31%.

In production it's worse than the old one.

What happened? The app logs `opened` first and then `watched`. In the sequence just before the watched video stood… `opened` for **the same video**. The model had learned: "What's opened gets watched." Correct, and worthless.

:::sort
prompt: Is it a peek into the future?
buckets: [Fine, Peek into the future]
items:
  - {text: "The sequence contains everything up to 10 seconds before the decision", into: Fine, why: "The system would have known that much live too."}
  - {text: "The video's total likes as of today", into: Peek into the future, why: "At the time it perhaps had 12. Take the number as it was then."}
  - {text: "Test and training people are different, but the period is the same", into: Peek into the future, why: "What was a hit on Friday, the model learned from others on Friday. In use, Friday is always still to come. Split by time."}
  - {text: "Events in the order in which they reached the server", into: Fine, why: "That's how the live system sees them. The order on the phone may differ if it was offline."}
:::

## The man who never closes the app

A night watchman lets videos run through every shift. 41,000 in a year. Attention over 41,000 entries is out of the question, with every request, in 20 ms.

So split it: the **last few hundred** exactly. The time before that is condensed into one long-term vector every night. And if you need something particular from the old history, you search it for entries that suit the candidate.

:::note
kind: warning
title: If you only follow, you lead in circles
text: "Aisha will have finished cooking at eight. If the feed is still showing haleem at ten, it has overdone it. So let fresh interests fade quickly, don't fill more than part of the feed with them, and pay attention to signs such as skipping."
:::

:::video
youtube_id: YBMwABIAZsw
title: "Transformers4Rec: Bridging the Gap between NLP and Sequential / Session-Based Recommendation"
channel: ACM RecSys
minutes: 18
why: "How far the comparison between language and actions goes, and where it stops."
:::

:::think
prompt: |
  A grocery delivery service wants to use a sequence model for "what's still missing from your basket?". How does a basket differ from a video feed? What would you predict, what goes into the sequence, and what's your simple comparison?
answer: |
  **Different:** in a basket, the order is often chance. Whether milk or bread went in first doesn't matter. What matters is **what's already in** and **how long ago the last purchase was**. And repeating is right here: milk every week is a service, not boredom.

  **Predict:** the probability that this product gets into *this* basket, given what's in it. As a label, take whole past baskets and hide one part. Take only what was put in *before* the end, not what was added after a suggestion, otherwise it learns from its own hints.

  **Into the sequence:** past baskets with their dates, and the current one as a set (without position information).

  **Simple comparison:** "What this person buys regularly, is due again and isn't in the basket yet." Due means: time since the last purchase divided by the usual gap. It's a query, not a model, and hard to beat. If the model isn't clearly better, stay with that.
:::
