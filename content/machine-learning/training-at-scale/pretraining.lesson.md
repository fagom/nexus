---
title: Pretraining, or guessing trillions of times
level: intermediate
minutes: 14
summary: "One simple exercise, repeated trillions of times, produces grammar, facts and a bit of logic. What goes in, what it costs, and what comes out."
outcomes:
  - Explain why guessing the next word teaches so much
  - Describe the steps that turn web pages into training text
  - Estimate the computing effort of a training run in two minutes
  - Say what a base model can do and what it can't do yet
key_points:
  - The task is always the same, namely to predict the next token.
  - The data are the product. A large part of the work is throwing things away.
  - "Computing effort ≈ 6 × parameters × tokens. From that you get GPUs, days and money."
  - Memory in training is about eight times as much as the model itself.
  - A base model continues texts. It becomes an assistant only in the next stage.
references:
  - {kind: article, title: "FineWeb: decanting the web for the finest text data at scale", url: "https://huggingface.co/spaces/HuggingFaceFW/blogpost-fineweb-v1", source: Hugging Face, minutes: 45, why: "The most open account of how text is made from the web, with an experiment for each filter."}
  - {kind: paper, title: "The Llama 3 Herd of Models", url: "https://arxiv.org/abs/2407.21783", source: Meta, minutes: 90, why: "Section 3 describes data, infrastructure and failures of a really large run in unusual detail."}
  - {kind: course, title: "Stanford CS336: Language Modeling from Scratch", url: "https://stanford-cs336.github.io/", source: Stanford, minutes: 60, why: "A whole course in which you build all of it yourself, from the tokenizer to training."}
  - {kind: paper, title: "Language Models are Few-Shot Learners", url: "https://arxiv.org/abs/2005.14165", source: OpenAI, minutes: 60, why: "The GPT-3 paper. It made clear that new abilities come from size alone."}
interview:
  - q: How long does it take to train a 70-billion-parameter model on 15 trillion tokens with 4,096 H100s?
    level: advanced
    a: "6 times 70e9 times 15e12 is 6.3e24 calculations. An H100 delivers just under 1e15 a second at 16 bits, of which I count on about 40 percent in practice, so 4e14. Times 4,096 that's 1.6e18 a second. That gives roughly 3.9 million seconds, about 45 days without interruptions. With failures and restarts I'd plan for around two months."
  - q: Why are duplicates in the training text harmful?
    level: intermediate
    a: "They waste computing time, the model memorises these passages word for word, which is a problem for privacy and copyright, and they give individual pages too much weight. If exercises from tests appear in them, evaluations are worthless as well. That's why similar documents are removed as well as exact copies, for example with MinHash."
---
Fill in the gap:

> The capital of Karnataka is ___.
> `for i in range(len(items)): print(items[___`
> Asha had ₹500 and spent ₹180, so she still has ₹___.
> The detective looked round and said: "The murderer is ___"

It's always the same game: guess the next word. But look at what you needed for it. Geography. Programming. Arithmetic. And for the last one, you'd have had to **understand the whole novel**.

That's the trick of pretraining. The exercise is simple, and to get really good at it, you have to learn a great deal about the world. Nobody has to write solutions. **The solution is always the next word**, and it's already there.

## First the text, and most of it goes in the bin

The internet is freely available, in archives such as Common Crawl. Open a random page from it, and you see: `Home | Login | Cart (0)`, then cookie notices, then the same product description as on 400 other pages.

A model learns to predict what it reads. **Feed it with rubbish and it becomes very good at rubbish.**

:::slides
title: From web page to training text
nodes:
  w: db 0,1.5 Web archive
  x: worker 3.8,1.5 Extract text
  f: guardrail 7.6,1.5 Filter
  d: worker 11.4,1.5 Remove duplicates
  m: dataset 15.2,1.5 Mix
frames:
  - title: "Extract"
    text: "Menus, adverts and code go. What remains is the actual text. It sounds trivial and already decides a lot."
    links: ["w ~> x"]
    hot: [x]
  - title: "Filter"
    text: "Too short? Mostly symbols? The wrong language? Then out. After that a small model judges: would this be in a good textbook? A large part of the pages is dropped here."
    links: ["x ~> f"]
    hot: [f]
  - title: "Remove duplicates"
    text: "The same text is on the web thousands of times. Exact copies are easy to find, nearly identical ones take a fingerprint method."
    links: ["f ~> d"]
    hot: [d]
  - title: "Mix"
    text: "Web text, books, code, maths, several languages. How much of each decides what the model can do later. More code, for example, also seems to help with logical tasks."
    links: ["d ~> m"]
    hot: [m]
:::

Whether a filter helps, nobody can tell by looking at it. So small models are trained with and without it, and compared. The largest teams spend a considerable part of their computing time on that.

:::quiz
questions:
  - q: "Exercises from a well-known maths test are in the training text. What happens?"
    options: ["The model gets better at maths", "Training gets slower", "Nothing, a few pages don't matter", "The test result looks better than the model really is"]
    answer: 4
    why: "It has seen the answers. This is called contamination. That's why the texts are searched for known tests before training."
  - q: "Why doesn't pretraining need people who write labels?"
    options: ["The labels are bought", "It learns without any goal", "The next word in the text is already the right answer", "Another model gives the answers"]
    answer: 3
    why: "That's what makes the amount possible. Nobody could write trillions of labels."
:::

## Two minutes on the whiteboard

How much does a run cost? There's a formula for that which is worth remembering:

> **Computing effort ≈ 6 × parameters × tokens**

Where does the 6 come from? For each token, every parameter is used once for a multiplication and an addition, so 2 operations going forwards. Going backwards takes about twice as much, 4. Together 6.

:::compare
title: 70 billion parameters, 15 trillion tokens
tabs:
  - label: Calculation
    text: |
      6 × 70 × 10⁹ × 15 × 10¹² = **6.3 × 10²⁴** operations.

      A number nobody can picture. So on we go.
  - label: Time
    text: |
      An H100 manages just under 10¹⁵ per second. In practice you get about 40% of that, so 4 × 10¹⁴.

      4,096 of them: 1.6 × 10¹⁸ per second.

      6.3 × 10²⁴ ÷ 1.6 × 10¹⁸ ≈ 3.9 million seconds = **45 days**.
  - label: Money
    text: |
      4,096 × 45 × 24 ≈ 4.4 million GPU hours. At $2.50 an hour (an example), that's **about $11 million**.

      For **one** run that works. The experiments before it often cost as much again.
:::

The formula has a limit. For a mixture of experts, you put in only the parameters that are active per token.

## It doesn't fit

A model with 70 billion parameters at 2 bytes is 140 GB. An H100 has 80. "So two of them," you might think.

But training needs far more than the weights:

:::bars
title: Bytes per parameter in training
unit: Byte
caption: "Usual setup with Adam. Together 16 bytes, so 1,120 GB for 70 billion, plus intermediate results."
items:
  - {label: "Weights (16 bit)", value: 2}
  - {label: "Gradients", value: 2}
  - {label: "Adam's memory and exact copy", value: 12}
:::

So the model has to be spread over many GPUs, which constantly exchange results. How that's done is covered in the lesson on distributed training. And with thousands of machines, **one breaks almost every day**. Then everything stops, because each step needs all of them. So the state is saved regularly.

:::sort
prompt: What helps against what?
buckets: [Better data, More computing power, Protection against failure]
items:
  - {text: "Remove nearly identical pages", into: Better data, why: "Less memorising, more learning per token."}
  - {text: "Save the state every 30 minutes", into: Protection against failure, why: "If a GPU dies, at most half an hour is lost."}
  - {text: "Give code a larger share", into: Better data, why: "The mixture shapes the abilities."}
  - {text: "Twice as many GPUs", into: More computing power, why: "Almost half the time, as long as the network keeps up."}
:::

## What comes out

After all these weeks, you ask your model: "How do I renew a certificate?"

It answers: "How do I check when my certificate expires? Is Let's Encrypt free? *Posted on 14 March. 3 replies.*"

It isn't broken. It has done what it learned: **continue a text that begins like this.** On the web, such a question is often in a forum among other questions.

:::cards
title: Base model, right or wrong?
items:
  - {front: "\"It knows many facts.\"", back: "**True**, but hazily. What was on the web a thousand times, it knows well. What was there twice, it often invents."}
  - {front: "\"It answers questions.\"", back: "**Not reliably.** You can lead it there, by starting the text so that an answer has to follow: \"Question: … Answer:\""}
  - {front: "\"It knows what happened yesterday.\"", back: "**Wrong.** Its knowledge ends with its training text. Anything newer has to be put in the prompt."}
  - {front: "\"It refuses harmful requests.\"", back: "**Wrong.** It continues whatever comes. Manners come later."}
:::

So it knows a great deal, and it has no idea that it's supposed to help. That's taught in the next stage, **post-training**, with far less data and a completely different way of learning.

:::video
youtube_id: zjkBMFhNj_g
title: "[1hr Talk] Intro to Large Language Models"
channel: Andrej Karpathy
minutes: 59
why: "The best overview for the start. The first 20 minutes cover exactly this lesson, \"compressing\" the internet into a file."
:::

:::think
prompt: |
  A company wants to train its own model with 7 billion parameters on 2 trillion tokens. It has 256 H100s. Estimate the duration. Before saying yes, which question would you ask?
answer: |
  6 × 7 × 10⁹ × 2 × 10¹² = 8.4 × 10²² operations.

  256 × 4 × 10¹⁴ = 1 × 10¹⁷ per second. That gives about 820,000 seconds, so **nine to ten days**. Around 58,000 GPU hours, at $2.50 roughly $150,000.

  So the computing time is no obstacle. **My question: why your own?** There are good open models of this size, trained on far more tokens. Whoever starts from zero has to collect, clean and test 2 trillion tokens, and that takes a team many months.

  Good reasons do exist: a language nobody else serves well, data that are quite unusual, such as genes or sensor readings, or a rule that every training source must be documented. "We want a model that knows our documents" isn't one of them. For that you use retrieval, or adapt an existing model.
:::
