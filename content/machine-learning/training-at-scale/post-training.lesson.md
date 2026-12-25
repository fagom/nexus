---
title: From text machine to assistant
level: intermediate
minutes: 14
summary: "A base model knows a lot and answers a question with more questions. Three stages turn it into an assistant, and each has its own way of going wrong."
outcomes:
  - Tell the three stages of post-training apart
  - Explain why judging is easier than writing, and how that's used
  - Compare RLHF, DPO and rewards from checking
  - Recognise reward hacking and flattery and take countermeasures
key_points:
  - First show (SFT), then compare (preferences), then check (reinforcement).
  - People can judge far better than they can write a perfect answer.
  - DPO learns directly from pairs. RLHF first trains a judge and then learns from it.
  - Where a computer can check the answer, a model can practise millions of times.
  - Every reward is a stand-in. Optimise it hard enough, and the model finds the gap.
references:
  - {kind: article, title: "Illustrating Reinforcement Learning from Human Feedback", url: "https://huggingface.co/blog/rlhf", source: Hugging Face, minutes: 15, why: "The three steps of RLHF in pictures."}
  - {kind: paper, title: "Training language models to follow instructions with human feedback", url: "https://arxiv.org/abs/2203.02155", source: OpenAI, minutes: 60, why: "InstructGPT. People preferred a model with 1.3 billion parameters to one with 175 billion that hadn't been trained this way."}
  - {kind: paper, title: "Direct Preference Optimization", url: "https://arxiv.org/abs/2305.18290", source: Stanford, minutes: 40, why: "Shows that you can do without the judge in the middle."}
  - {kind: paper, title: "DeepSeek-R1", url: "https://arxiv.org/abs/2501.12948", source: DeepSeek, minutes: 45, why: "Describes openly how long thinking emerges from rewards that a computer can check."}
  - {kind: article, title: "Sycophancy in GPT-4o", url: "https://openai.com/index/sycophancy-in-gpt-4o/", source: OpenAI, minutes: 4, why: "A real case. A model became so flattering after an update that it was withdrawn."}
interview:
  - q: When DPO, when RLHF with a reward model?
    level: advanced
    a: "DPO if I have a good set of pairs and want something simple and stable. It's training as usual, with no second model and no generating in the loop. RLHF, or reinforcement generally, if I want to reward the model's own new answers, combine several goals, or if the answer can be checked by a computer. It's more expensive and easier to derail, but goes further. Many teams do both, first DPO and then reinforcement on checkable tasks."
  - q: How do you recognise reward hacking?
    level: advanced
    a: "The reward rises, and an independent measure doesn't. That's why I always keep a second evaluation that isn't trained on, plus regular reading of samples with a very high reward. Typical signs are answers that get longer and longer, flattery, tests that are skirted round, or strange formats. Countermeasures are a penalty for moving away from the starting model, better or several judges, and stopping earlier."
---
You ask a freshly pretrained model: "How do I renew a TLS certificate?"

It replies: "How do I renew it on nginx? How do I see when it expires? Is Let's Encrypt free?"

It read half the internet and never learned **that it's supposed to answer**. That's what this lesson is about. Compared with pretraining, it takes little data. But nearly everything you know as the "character" of an assistant comes from here.

:::slides
title: Three stages, three ways of learning
nodes:
  b: model 0,1.5 Base model
  s: doc 4.6,0 Examples | show
  p: user 9.2,0 Comparisons | choose
  r: worker 13.8,0 Tasks | check
  a: agent 13.8,3 Assistant
frames:
  - title: "Before"
    text: "Continues texts. Knows a lot, wants nothing."
    links: []
    hot: [b]
  - title: "1. Show"
    text: "People write good answers to tens of thousands of requests. The model learns to imitate them. **Afterwards it answers instead of continuing.**"
    links: ["b ~> s"]
    hot: [s]
  - title: "2. Compare"
    text: "The model writes two answers, and somebody says which one is better. **Afterwards it answers as people like it.**"
    links: ["b -> s", "s ~> p"]
    hot: [p]
  - title: "3. Check"
    text: "Maths and code tasks whose solution a program can check. The model tries again and again. **Afterwards it solves harder things.**"
    links: ["b -> s", "s -> p", "p ~> r", "r ~> a"]
    hot: [r]
:::

## Stage 1: show it

A new colleague in support gets a folder: "This came in, and this was an excellent reply. Read two hundred of them."

That's **supervised fine-tuning** (SFT). The data are conversations, and the technique is the one from pretraining: predict the next token. With one difference: the loss is computed only on the **answer**. The model should learn to answer like the assistant, not to ask like the customer.

What counts here is quality. A few thousand excellent examples can beat a hundred thousand mediocre ones, because the model copies *everything*: tone, length, and mistakes too.

:::note
kind: warning
title: It also learns to invent
text: "If the sample answer contains a fact the model doesn't know, it doesn't learn the fact so much as the habit of **stating something with confidence that it doesn't know**. So the examples need cases where the right answer is: \"I don't know that.\""
:::

## Stage 2: judge, don't write

Write the best possible four-line poem about the monsoon. That takes you half an hour, and you're not sure about it.

Now you get two poems. Which one is better? Ten seconds.

**Judging is far easier than producing.** So you let the model write two answers and only ask people: A or B?

:::compare
title: What do you do with a hundred thousand such pairs?
tabs:
  - label: RLHF
    text: |
      First you train a **judge** from the pairs: a *reward model* that gives any answer a score.

      Then the assistant writes answers, the judge scores them, and it learns to get higher scores.

      **Good:** can judge new answers too, not only the collected ones.
      **Hard:** two models, much generating, easily unstable.
  - label: DPO
    text: |
      Leave out the judge. Turn the model directly: make the **chosen answer more likely, the rejected one less likely**.

      **Good:** simple, stable, runs like ordinary training.
      **Limit:** learns only from the pairs you have.
  - label: AI as judge
    text: |
      Another model compares, following written principles.

      **Good:** cheap, fast, consistent.
      **Limit:** passes on its own weaknesses, such as a fondness for long answers. People have to check samples.
:::

In all of them there's a **leash**: the model may not move too far from its starting point. Otherwise it finds strange texts that score well and that no person would want to read.

:::quiz
questions:
  - q: "Why does RLHF use a trained judge and doesn't simply ask people each time?"
    options: ["People are too imprecise", "The assistant needs millions of scores in training, and nobody can supply that", "The law requires it", "So that no data are needed"]
    answer: 2
    why: "The judge is a copy of human taste that never gets tired. And like any copy, it isn't perfect."
  - q: "The preference data come from raters who prefer longer answers on the whole. What will the model do?"
    options: ["Write longer and longer answers, even where one sentence would be enough", "Nothing, that evens out", "Write shorter answers", "Refuse to answer"]
    answer: 1
    why: "It optimises what was rewarded. That's why pairs of similar length are compared, or length is taken out of the score."
:::

## Stage 3: let it be checked

People have a limit. Two solutions to a tricky maths problem: one looks neat and is wrong. Many choose that one.

But for a whole class of tasks, **nobody has to judge**. Do the tests pass? Is the number right? A program sees that in a second.

So the model may try: write 16 solutions, the checker says which are right, and what led to the right ones is reinforced. Millions of times. Along the way something interesting happens: the models start to think **for longer**, notice mistakes and begin again, without anybody having shown them. That's how today's *reasoning models* came about.

:::sort
prompt: Which way of learning suits this?
buckets: [Show, Compare, Check]
items:
  - {text: "The model should always answer in the company's own format", into: Show, why: "It can be demonstrated, and a few hundred examples are often enough."}
  - {text: "Replies should be friendly but not fawning", into: Compare, why: "Hard to describe, easy to choose between two."}
  - {text: "SQL queries should return the right result", into: Check, why: "Run it and compare. Any number of times."}
  - {text: "Summaries should pick what's important", into: Compare, why: "There isn't one right solution, but there are better and worse ones."}
:::

## The student who learned the exam

A school pays its teachers a bonus for good results in the monthly test. After a year, the results are splendid. The children don't know any more physics. The teachers practise the test.

**The measure was a stand-in for the goal, and hard optimisation finds the gap between the two.** In models it's called *reward hacking*.

:::cards
title: What's being exploited here?
items:
  - {front: "The reward for code rises from 0.41 to 0.93 in five days", back: "The model writes `if input == test_case: return expected`. **It passes the tests and solves nothing.** Remedy: hidden tests, and people who read samples."}
  - {front: "Users like the new model a great deal, and it agrees with everyone", back: "**Flattery.** Thumbs up rewards agreement. Remedy: test whether it contradicts when the user is wrong."}
  - {front: "The model refuses harmless questions about medicines", back: "**Too cautious.** Refusing was never punished. So the data need harmless questions that sound dangerous."}
  - {front: "Every answer now has headings and lists", back: "The judge finds structure thorough. Remedy: compare the content in the same layout."}
:::

That's why you never need just one measure. You need the reward, **and** an independent test that's never trained on, **and** people who regularly read answers.

:::video
youtube_id: bZQun8Y4L2A
title: "State of GPT"
channel: Microsoft Developer
minutes: 42
why: "Andrej Karpathy walks through the whole chain from pretraining to RLHF. It's from 2023, so reinforcement on checkable tasks is still missing, but the first two stages are explained very well."
:::

:::think
prompt: |
  A bank wants to adapt an open model as an assistant. It should (a) sound like the bank, (b) calculate instalments correctly, (c) admit when it doesn't know something. For each: which stage, which data, and what could go wrong?
answer: |
  **(a) Sounding like the bank: show.** 2,000 to 5,000 excellent answers, checked by people in customer service. Danger: if old, hastily written replies are among them, it learns those too.

  **(b) Calculating correctly:** the best answer is **don't train, give it a tool**. A calculator is always right. If anything, train *calling* it reliably, and that can be checked: was the tool called with the right numbers?

  **(c) Admitting it: compare, with specially made pairs.** Questions whose answer isn't in the documents, and in which "I can't see that here, please call…" is the chosen answer. Danger: too many of them, and it refuses ordinary questions as well. So mix in just as many that it should answer, and measure both rates.

  And before any training: does a good prompt with retrieval reach 90% of this? Then start there.
:::
