---
title: Attention and the transformer
level: beginner
minutes: 13
summary: How a model decides which earlier words matter for the next one. No mathematics, but the real idea.
outcomes:
  - Explain attention to a colleague with one example
  - Describe the path of a token through the layers
  - Say why long inputs are slow and expensive
key_points:
  - The meaning of a word depends on others, so each token looks back at the earlier ones.
  - Every token asks a question, offers a label and carries content.
  - Many layers repeat this, from simple patterns up to ideas.
  - The model writes one token at a time, and reads everything before it each time.
references:
  - {kind: article, title: The Illustrated Transformer, url: "https://jalammar.github.io/illustrated-transformer/", source: Jay Alammar, minutes: 30, why: "The pictures that taught a whole generation. Read it after this lesson."}
  - {kind: docs, title: Transformer Explainer, url: "https://poloclub.github.io/transformer-explainer/", source: Georgia Tech, minutes: 15, why: "A small real model runs in your browser. Type a sentence and watch the attention."}
  - {kind: paper, title: Attention Is All You Need, url: "https://arxiv.org/abs/1706.03762", source: Vaswani and others, minutes: 45, why: "The paper from 2017 that started it. Short, and surprisingly readable after the other two."}
interview:
  - q: Explain attention without formulas.
    level: beginner
    a: To understand a word, you often need other words. In "the trophy didn't fit in the suitcase because it was too big", the word it needs trophy. Attention lets each token score all the earlier tokens for how relevant they are, and then take in a mix of their information according to those scores. After several rounds, the vector for it carries the fact that it is the trophy.
  - q: Why does the cost of processing a prompt grow faster than its length?
    level: intermediate
    a: Each token is compared with all the earlier ones, so the comparisons grow roughly with the square of the length. In practice other parts of the network grow linearly and dominate for short prompts, and there are optimised kernels and attention variants. But for very long inputs attention is what hurts, and the memory for the keys and values grows with every token.
deeper: [machine-learning/deep-learning/attention, machine-learning/deep-learning/transformers]
---
*"The trophy didn't fit in the suitcase because it was too big."*

What was too big? You knew at once: the trophy. Now change the last word to *small*. Suddenly "it" is the suitcase.

You did this without effort, by looking back at the other words and picking the one that mattered. Teaching a machine that trick took decades. The solution is called **attention**, and nearly every language model you've heard of is built on it.

## Looking back at what matters

In the last lesson each token got its own list of numbers, a position in a space of meanings. But a word alone isn't enough. "It" means nothing by itself. "Bank" can be by a river or full of money.

So each token looks at the earlier ones and collects what it needs.

:::slides
title: What does “it” refer to?
nodes:
  a: doc 0,0 trophy
  b: doc 3.4,0 suitcase
  c: doc 6.8,0 fit
  i: llm 3.4,3.2 it
  n: doc 9.6,3.2 “it”, updated
frames:
  - title: "“It” asks a question"
    text: "Roughly: “I'm a pronoun. Which thing do I stand for?” The model learned during training that this is a useful question for such words."
    links: []
    hot: [i]
  - title: Every earlier word is compared with it
    text: Each word has a label that says what it offers. The better the label fits the question, the higher the score.
    links: ["a -> i: 0.72", "b -> i: 0.21", "c -> i: 0.07"]
  - title: It takes a mix
    text: “It” takes in most from *trophy*, a little from *suitcase*, and hardly anything from *fit*.
    links: ["a ~> i: a lot", "b ~> i: a little"]
  - title: Now “it” knows more
    text: Its numbers have changed. They now carry something like “the trophy, an object that may be too big”.
    links: ["i ~> n: new meaning"]
:::

The numbers in this example are made up, but the mechanism is real. In technical texts you'll find three names for its parts:

- the **query** is the question a token asks
- the **key** is the label by which others find it
- the **value** is the content that it hands over

Remember *key* and *value*. They come back in the serving module, where keeping them in memory turns out to be the most important trick for speed.

## Many eyes at once

One question isn't enough. While one part looks for what "it" means, another may look for the verb, and a third for the opening bracket that needs closing. So attention happens **many times in parallel**. Each of these is called a *head*, and each learns its own kind of question.

Nobody assigns these jobs. They emerge in training, because they help to predict the next word.

## Up through the layers

One round of looking back is followed by a small network that works on each token by itself. Together they form a **layer**. A large model has dozens of them, stacked on top of each other.

:::slides
title: The way to the next word
nodes:
  t: doc 0,1.5 Tokens so far
  a: service 3.4,1.5 Layer 1
  b: service 6.8,1.5 Layer 30
  c: service 10.2,1.5 Last layer
  p: doc 13.6,1.5 Next token
frames:
  - title: At the bottom, simple things
    text: "Early layers handle what's close: which pieces belong to one word, which adjective belongs to which noun."
    links: ["t ~> a"]
  - title: In the middle, meaning
    text: Each layer works with what the ones before it found out. So the later ones can deal with ideas, such as who is speaking and what this is about.
    links: ["a ~> b"]
  - title: At the top, a guess
    text: "The last layer turns it all into a score for each token in the list. For “The capital of France is”, *Paris* gets nearly everything."
    links: ["b ~> c", "c ~> p: Paris, 97%"]
  - title: And again from the start
    text: One token is chosen and added to the text. The whole process repeats for the next one. An answer of 300 tokens means 300 rounds.
    links: ["p ~> t: add and repeat"]
:::

That's a **transformer**. Look back, think, repeat, guess, add, start again.

:::quiz
questions:
  - q: "In “She went to the bank to fish”, how does the model get the right meaning of *bank*?"
    options: ["It looks it up in a dictionary", "It asks the user", "Other words around it change its representation", "It always takes the most common meaning"]
    answer: 3
    why: "In layer after layer, information is mixed between the words, so what surrounds a word shapes its meaning."
  - q: "How many times does the model run to write an answer of 200 tokens?"
    options: ["Once", "Once for each sentence", "It depends on the question", "About 200 times"]
    answer: 4
    why: "One round for each token. That's why long answers take long, and why the later lessons on speed care so much about this loop."
:::

## What this means for your system

You can use the model without all this. But three facts follow from it that you'll meet every week:

- **Reading is quick, writing is slow.** The input can be processed all at once. The output comes one token after another.
- **Long inputs cost more than you'd think.** Each token looks at all those before it. Twice the length means more than twice the comparisons.
- **Everything in the prompt has influence.** Attention spreads over whatever is there. If you fill the prompt with irrelevant pages, they take part as well. A clean prompt isn't only cheaper, it's *better*.

:::note
kind: insight
title: It doesn't look anything up
text: "The model has no table with “France: Paris”. The knowledge is spread over billions of numbers that were adjusted in training. That's why it can combine ideas so freely, and also why it can't tell you where it learned something."
:::

:::video
youtube_id: wjZofJX0v4M
title: "Transformers, the tech behind LLMs"
channel: 3Blue1Brown
minutes: 27
why: "Beautiful animations of exactly this path. If you watch one video in this module, take this one. The next chapter covers attention in detail."
:::

:::order
prompt: Put the path from your text to the first word of the answer in order.
items:
  - The text is cut into tokens
  - Each token becomes an embedding
  - Tokens exchange information through attention, layer after layer
  - The last layer scores each possible next token
  - One token is chosen and added to the text
why: "Then the last three steps repeat until the answer is complete."
:::

:::think
prompt: |
  A colleague pastes a 200-page manual into the prompt for each question, “because the window is big enough”. The answers are slow and sometimes miss the right passage. Explain why, using what you learned here.
answer: |
  Slow, because the model has to process all 200 pages before the first word appears, about 120,000 tokens for each question. And it misses passages because attention isn't free: the few sentences that matter compete with thousands of others that look similar. Researchers have measured that quality drops as the input grows, even when it fits. Two improvements suggest themselves. Send only the relevant sections, which is retrieval. Or, if the manual stays the same for all questions, let the provider keep the processed form, which is prompt caching. That solves the cost and the speed, but not the distraction.
:::
