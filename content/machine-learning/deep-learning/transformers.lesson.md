---
title: Inside a transformer
level: intermediate
minutes: 15
summary: "A meeting, then everyone at their own desk, and that eighty times. What a block does, why the residual connection matters, and which of the three kinds suits which task."
outcomes:
  - Name the parts of a transformer block and what each is for
  - Follow a text from the input to the next token
  - Choose between encoder, decoder and encoder-decoder
  - Estimate where the parameters and the time go
key_points:
  - A block has two parts, attention (words talk to each other) and a feed-forward layer (each word thinks for itself).
  - Each part only adds something to what's there. That's why very deep stacks can be trained at all.
  - Position has to be put in explicitly, otherwise the order of the words would be lost.
  - Encoders understand finished text, decoders write new text.
  - Writing happens token by token. That's why the length of the answer determines the time.
references:
  - {kind: article, title: "The Illustrated Transformer", url: "https://jalammar.github.io/illustrated-transformer/", source: Jay Alammar, minutes: 25, why: "The best-known explanation in pictures. It describes the original with encoder and decoder."}
  - {kind: article, title: "LLM Visualization", url: "https://bbycroft.net/llm", source: Brendan Bycroft, minutes: 20, why: "Walk through a small GPT in 3D, number by number."}
  - {kind: paper, title: "Attention Is All You Need", url: "https://arxiv.org/abs/1706.03762", source: Google, minutes: 40, why: "The original. Figure 1 is worth comparing with today's decoder-only models."}
  - {kind: video, title: "Let's build GPT: from scratch, in code, spelled out", url: "https://www.youtube.com/watch?v=kCc8FmEb1nY", source: Andrej Karpathy, minutes: 116, why: "Two hours in which a working small GPT is written. Afterwards nothing about this lesson is abstract any more."}
interview:
  - q: What are residual connections for?
    level: intermediate
    a: "Every sub-layer adds its result to the input and doesn't replace it. That gives a direct path through all the layers. Going forwards, the original information isn't lost. Going backwards, the gradient arrives at the first layers without being multiplied smaller eighty times. It also makes it easy for a layer to do nothing. Without them, very deep transformers practically can't be trained."
  - q: When would you still use an encoder such as BERT today?
    level: intermediate
    a: "For large volumes of simple decisions about finished text, such as spam, topic, language, embeddings or reranking. It reads in both directions, gives the answer in one pass, and is small enough for a few milliseconds on cheap hardware. A large decoder can do it too, but costs many times more per request. I'd use that one to create the labels, and then train the small one with them."
---
You type "Scale the cache", and a transformer continues. In this lesson, we follow those three words from top to bottom through the machine.

You've already met attention. Here we look at what's **around** it. And that's surprisingly little.

## Getting in: three moves

A network can only calculate. So text has to become numbers.

1. **Cut it up.** The text is split into tokens: `Scale`, ` the`, ` cache`. Each has a fixed number.
2. **Look it up.** For every number, there's a row in a large table: its vector. In a large model that's several thousand numbers.
3. **Say where it is.** Attention compares every word with every other one, but it doesn't know **which came first**. "Dog bites man" and "man bites dog" would be the same to it. So the position is worked in. Today mostly with *rotary embeddings* (RoPE), which turn queries and keys a little further for each position.

## One block: meeting, then desk

Everything that follows is a single building block, repeated many times. It has two halves.

Think of a team working on a document. **First there's a meeting**, where people exchange what they know. **Then everyone goes to their own desk** and thinks. Then comes the next meeting.

:::slides
title: The word "cache" on its way through a block
nodes:
  e: doc 0,1.5 "cache" | its vector
  a: model 4,0 Attention | the meeting
  p1: service 7,1.5 +
  f: model 10,0 Feed-forward | the desk
  p2: service 13,1.5 +
frames:
  - title: "The meeting"
    text: "\"cache\" looks at \"Scale\" and \"the\" and learns that it's about **enlarging** something. This is the only place where words talk to each other."
    links: ["e ~> a"]
    hot: [a]
  - title: "Add, don't replace"
    text: "What it learned is **added** to the old vector. \"cache\" stays \"cache\" and now additionally knows that it's to be scaled."
    links: ["e -> p1: the original", "a ~> p1: something new"]
    hot: [p1]
  - title: "The desk"
    text: "Now a small neural network, the same for every word, works on each vector alone. A large part of the knowledge from training is probably stored here, for example that caches can be scaled with more nodes."
    links: ["p1 ~> f"]
    hot: [f]
  - title: "Add again"
    text: "This result is added as well. The vector comes out **the same size** as it went in. So the next block can follow straight away."
    links: ["p1 -> p2", "f ~> p2"]
    hot: [p2]
:::

Before each half, the numbers are also brought back to a sensible size (*normalisation*). Otherwise they'd grow out of hand over many blocks.

The **adding** looks unimposing and is decisive. Thanks to it, there's a direct road from the first block to the last. Information can travel along it unharmed, and so can the gradient in training. Without it, a stack of eighty couldn't be trained.

:::quiz
questions:
  - q: "In which part do words exchange information?"
    options: ["In both halves", "Only in attention", "Only in the feed-forward layer", "Only in the last layer"]
    answer: 2
    why: "The feed-forward layer sees each word on its own. If a word needs something from another, it has to fetch it in the meeting."
  - q: "What would happen if position weren't worked in?"
    options: ["The model would be slower", "Long texts wouldn't fit any more", "The order would hardly play a role, and \"dog bites man\" would be like \"man bites dog\"", "It could only learn one language"]
    answer: 3
    why: "Attention looks at a set of words, not a sequence. Strictly speaking, the mask gives a small hint about the order, but that isn't enough."
:::

## Eighty times

A large model is this block, stacked: dozens of times, sometimes more than a hundred. All built the same, each with its **own weights**.

What happens in between can be examined roughly: early layers tend to deal with word forms and grammar, middle ones with meaning and facts, and late ones with what comes next. The borders are blurred.

At the end there's one vector for each word. The last one is compared with every row of the vocabulary, and out comes a **probability for each possible next token**. Nothing more than that.

:::bars
title: Where the parameters are
unit: "%"
caption: "Rough shares in a classic, dense decoder. In detail it depends on the model."
items:
  - {label: "Feed-forward layers", value: 65}
  - {label: "Attention", value: 32}
  - {label: "Vocabulary table and the rest", value: 3}
:::

So most weights sit at the desk, not in the meeting. That's where **mixture of experts** comes in. In place of one feed-forward layer, there are dozens, and a small switch sends each token to only a few of them. The model has far more weights and hardly calculates more per token. In memory, however, all of them have to be there.

## Writing, one token at a time

The model only ever predicts **one** token. For an answer with 300 words, it runs about 400 times:

```text
in: The capital of France is                 out:  Paris
in: The capital of France is Paris           out: ,
in: The capital of France is Paris,          out:  known
...
```

Two things follow from this, and you'll meet them all the time:

- **The length of the answer determines the duration.** A long question with a short answer is fast. The reverse is slow.
- **Much would be calculated twice.** So keys and values of all previous words are kept. That's the **KV cache**. It saves computing time and costs a lot of memory.

:::order
prompt: One round of writing. In what order?
items:
  - "Take the last token and look up its vector"
  - "Run it through all the blocks, with the KV cache for everything earlier"
  - "Turn the last vector into probabilities for the whole vocabulary"
  - "Pick one token"
  - "Append it, and start again from the front"
why: "The picking happens outside the network. Whether the model answers soberly or imaginatively is decided there, with settings such as temperature."
:::

## Three kinds

The original from 2017 translated from English to German, and had two halves. Since then, the family has split. The difference is **who may look at whom**.

:::compare
title: Who may look at whom?
tabs:
  - label: Encoder only
    text: |
      **Everyone looks at everyone**, forwards and backwards. The finished text goes in, and an understanding of it comes out.

      Examples: BERT and its successors, most embedding models, rerankers.

      **For:** classifying, searching, finding names. Small, fast, cheap.
  - label: Decoder only
    text: |
      **Only backwards.** It's always about the next token.

      Examples: GPT, Claude, Llama, Gemini.

      **For:** writing, answering, programming. By now for almost everything, because any task can be put as a text to be continued.
  - label: Both
    text: |
      One half reads everything, the other writes and keeps looking over at the first.

      Examples: T5, Whisper for speech recognition.

      **For:** turning one thing into another, such as sound into text.
:::

:::sort
prompt: What do you take?
buckets: [Encoder, Decoder]
items:
  - {text: "Sort 50 million comments a day into harmless or harmful, in 5 ms each", into: Encoder, why: "One pass, a small model, one decision. A large decoder would be many times more expensive."}
  - {text: "Answer customer emails", into: Decoder, why: "New text has to be written."}
  - {text: "Compute vectors for a product search", into: Encoder, why: "It's about understanding a finished text."}
  - {text: "Explain and correct code", into: Decoder, why: "Generating again, and with a lot of general knowledge."}
:::

:::video
youtube_id: wjZofJX0v4M
title: "Transformers, the tech behind LLMs"
channel: 3Blue1Brown
minutes: 27
why: "The way from text to vector and back to a probability, with real sizes from GPT-3."
:::

:::think
prompt: |
  A small transformer has a vector length of 512, 6 blocks and a vocabulary of 32,000. The feed-forward layer widens to 2,048 and goes back again. Roughly how many weights are there? (Attention needs four tables of 512 × 512 per block.) And how much memory with 2 bytes each?
answer: |
  **Per block:**

  - Attention: 4 × 512 × 512 ≈ 1.05 million
  - Feed-forward: 512 × 2,048 + 2,048 × 512 ≈ 2.1 million

  Together about 3.15 million, times 6 blocks ≈ **18.9 million**.

  **Vocabulary table:** 32,000 × 512 ≈ **16.4 million**.

  Together about 35 million weights, or 70 MB at 2 bytes.

  Did you notice something? In a small model, the vocabulary makes up almost half. In a large one, it practically disappears, because the blocks grow with the **square** of the vector length and the vocabulary table only linearly. That's why shares from large models can't simply be carried over to small ones.
:::
