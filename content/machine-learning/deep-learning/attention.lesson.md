---
title: Attention, looked at closely
level: intermediate
minutes: 15
summary: "How a word finds out which other words matter to it. With a small calculation by hand, and with the reason why long texts become expensive."
outcomes:
  - Explain query, key and value with an everyday example
  - Work through one attention calculation with small numbers
  - Say what several heads and the mask are for
  - Estimate how the cost grows with length, and name ways out
key_points:
  - Attention mixes into each word the information from other words, weighted by how well they fit.
  - "Query: what am I looking for? Key: what do I offer? Value: what do I pass on?"
  - Several heads look for several relations at the same time.
  - The mask stops a word from seeing the future. Without it, a language model would copy.
  - Ten times the length means a hundred times the comparisons.
references:
  - {kind: paper, title: "Attention Is All You Need", url: "https://arxiv.org/abs/1706.03762", source: Google, minutes: 40, why: "The original from 2017. After this lesson, section 3 is easy to read."}
  - {kind: article, title: "Transformer Explainer", url: "https://poloclub.github.io/transformer-explainer/", source: Georgia Tech, minutes: 15, why: "A small real model in your browser. Type a sentence and see the attention for every head."}
  - {kind: article, title: "The Annotated Transformer", url: "https://nlp.seas.harvard.edu/annotated-transformer/", source: Harvard NLP, minutes: 60, why: "The paper, line by line as code that runs."}
  - {kind: paper, title: "FlashAttention", url: "https://arxiv.org/abs/2205.14135", source: Stanford, minutes: 35, why: "The same calculation, arranged so that it copies less in memory. It's standard almost everywhere today."}
interview:
  - q: Why are the scores divided by the square root of the dimension?
    level: intermediate
    a: "Because a dot product over many dimensions becomes large, simply because so many terms are added. With large values, softmax gives nearly everything to one word, and then the gradient is almost zero, so nothing more is learned. Dividing by the root of the key dimension brings the spread back to about one."
  - q: What does it cost to double the context length?
    level: intermediate
    a: "The comparisons grow fourfold, because every token is compared with every other. The KV cache, on the other hand, only doubles. While reading the prompt, I notice the fourfold growth. While writing, each new token compares itself with all earlier ones, so each step gets about twice as slow. FlashAttention saves memory traffic, not calculations. Sliding windows and sparse attention save calculations, but some words then don't see each other directly."
---
Read these two sentences:

> The server crashed because **it** ran out of memory.
> The server rejected the request because **it** was malformed.

In the first, "it" is the server. In the second, "it" is the request. You didn't have to think about it for a second, although the word is the same both times.

What helped you were the **other words**. Servers run out of memory. Requests are malformed. Attention is the calculation that does precisely this.

## A room full of people

You're at a meet-up and have a problem: your database has become slow. There are thirty people in the room. What do you do?

You know **what you're looking for**: someone who knows databases. Everybody wears a badge with **what they can do**: "React", "Postgres", "Recruiting". You compare, go to the person with "Postgres", and listen to **what they say**. A bit to the person with "Linux" too.

Those are the three roles in attention:

| | In the room | In the model |
|---|---|---|
| **Query** | what you're looking for | what this word needs from others |
| **Key** | the badge | what this word offers |
| **Value** | what the person tells you | what this word passes on |

Badge and content are separate, and that's deliberate. What makes someone easy to find isn't the same as what they have to say.

**Every word has all three.** They come from its vector, multiplied by three learned tables of weights. What's worth asking and offering, the model has learned in training.

## Once by hand

We calculate "it" in the first sentence, with only three other words and tiny vectors.

:::slides
title: How "it" becomes the server
nodes:
  i: note 0,1.5 it | query
  s: doc 5.4,0 server | key
  m: doc 5.4,1.5 memory | key
  b: doc 5.4,3 because | key
  n: panel 11,1.5 new "it"
frames:
  - title: "1. Compare"
    text: "The query of \"it\" is compared with each key, using the dot product. **server 3.0, memory 1.6, because 0.1.** The better the fit, the higher."
    links: ["i ~> s: 3.0", "i ~> m: 1.6", "i ~> b: 0.1"]
  - title: "2. Make shares out of it"
    text: "Softmax turns the numbers into shares that add up to 100%: **server 77%, memory 19%, because 4%.**"
    links: ["i -> s: 77%", "i -> m: 19%", "i -> b: 4%"]
    hot: [s]
  - title: "3. Mix"
    text: "Now the **values** are added up in these shares. Out comes a new vector for \"it\", which consists mainly of \"server\", with a touch of \"memory\"."
    links: ["s ~> n: 77%", "m ~> n: 19%", "b ~> n: 4%"]
    hot: [n]
:::

And that's already the famous formula. You can read it now:

```text
Attention(Q, K, V) = softmax( Q·Kᵀ / √d ) · V
                              └ compare  └ keep it small
                     └ shares                 └ mix
```

The `√d` is only a brake. With 128 dimensions you add up 128 products, and the scores become large for no good reason. Softmax would then give 100% to one word and nothing to the others. Dividing prevents that.

All words do this **at the same time**. For the graphics card, it's one large multiplication of tables. That's the reason why this approach replaced its predecessors, which read word by word.

:::quiz
questions:
  - q: "What do the shares after softmax tell you?"
    options: ["How much of each word's value flows into the new vector", "How likely each word is as the next one", "How important the words are for the whole text", "How rare the words are"]
    answer: 1
    why: "They always apply to one word that's asking. For the next word, the shares are quite different."
  - q: "Why are there separate keys and values, and not just one vector for both?"
    options: ["It saves memory", "Because the formula requires it", "So that long texts work", "So that a word can be easy to find for one reason and pass on something else"]
    answer: 4
    why: "The badge says \"Postgres\". What the person tells you is the solution to your problem. With one vector, the two would have to be the same."
:::

## Several questions at once

"The **lawyer** the company hired **last year** finally **signed** the **contract**."

To understand "signed", you need to know who, what and when. But the shares only add up to 100%. Whoever puts 80% on "lawyer" has little left for "contract".

So there are **several heads**. Each has its own small tables for query, key and value, asks its own question, and the answers are put side by side at the end. Large models have dozens per layer.

You won't find a head labelled "who?", though. In studies, some do follow understandable patterns, such as "look at the previous word" or "look for where this word appeared before". Many can't be described in words.

## No peeking

A language model learns by guessing the next word. In training, the whole sentence is already there. Without any precaution, attention would simply **look at the solution**.

So there's a **mask**: each word may only look at itself and backwards. The scores to the right are set to minus infinity, and after softmax that's 0%.

:::sort
prompt: Mask, or look in both directions?
buckets: [With a mask, In both directions]
items:
  - {text: "Write an answer word by word", into: With a mask, why: "The future doesn't exist yet. The training has to imitate that."}
  - {text: "Decide whether a finished review is positive", into: In both directions, why: "The text is there in full. The \"but\" at the end may change the beginning."}
  - {text: "Compute an embedding for an article", into: In both directions, why: "The usual choice, for the same reason. Though there are embedding models built from masked models too."}
:::

## Why length is expensive

Every word compares itself with every other. That's `n × n`.

:::bars
title: Comparisons per head and layer
unit: million
caption: "10 times the length, 100 times the comparisons."
items:
  - {label: "An email (1,000 tokens)", value: 1}
  - {label: "A long article (5,000)", value: 25}
  - {label: "A report (10,000)", value: 100}
  - {label: "A short book (50,000)", value: 2500}
:::

That's why there are many attempts to save something. It's worth knowing **what** each of them saves:

:::cards
title: Four ways out, and the price of each
items:
  - {front: "FlashAttention", back: "Calculates **exactly the same**, but so that less has to be copied between slow and fast memory. No loss. Practically always on."}
  - {front: "Fewer keys and values (grouped-query attention)", back: "Several heads share keys and values. **Shrinks the KV cache**, the memory that fills up while writing. Hardly any loss of quality."}
  - {front: "Sliding window", back: "Each word only looks at the last 4,000, say. **The cost grows only linearly.** What's further away arrives only indirectly, passed on from layer to layer."}
  - {front: "Linear attention and state-space models", back: "Do without the full comparison and carry on a compact summary. Very fast over long distances, but weaker at finding one exact passage. Often mixed with normal layers."}
:::

:::note
kind: insight
title: Long isn't the same as well read
text: "Even if a million tokens fit in, the shares have to add up to 100%. A single important sentence competes with a great deal of unimportant text. So less, and suitable, context often gives better answers than a lot. And it's cheaper."
:::

:::video
youtube_id: eMlx5fFNoYc
title: "Attention in transformers, step-by-step"
channel: 3Blue1Brown
minutes: 26
why: "The same calculation as a film, with large matrices and good pictures. Watch it after this lesson, and nearly everything will be familiar."
:::

:::think
prompt: |
  Your service summarises contracts. With 8,000 tokens, reading takes 0.4 seconds. A customer brings one with 80,000. A colleague estimates 4 seconds. What do you think, and what could you suggest besides a larger machine?
answer: |
  The colleague calculated linearly. The comparisons grow by 10 × 10 = 100. In the worst case that would be 40 seconds.

  In reality it will be **somewhere in between**, because attention is only part of the work. The other part, the feed-forward layers, really does grow only tenfold. The longer the text, the more attention dominates. So measure with 20,000 and 40,000 before promising anything.

  **Without a larger machine:**

  - Split the contract along its clauses, summarise each part and then the summaries. Many parts can run at once. The price is that references between far-apart clauses can get lost.
  - Fetch only the clauses that are needed for the question.
  - If the same contract is asked about several times, keep the computed beginning (prompt caching). Then you pay for the reading once.
:::
