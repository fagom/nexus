---
title: Prompt, retrieve, fine-tune, or leave AI out
level: beginner
minutes: 12
summary: Most teams reach for the heaviest tool first. Here is the order that saves months, and how to know when to move on.
outcomes:
  - Match a problem to the cheapest approach that solves it
  - Explain what retrieval fixes and what fine-tuning fixes
  - Recognise problems that don't need a model
key_points:
  - Start with ordinary code, then a prompt, then retrieval. Fine-tuning comes last.
  - Retrieval gives the model facts. Fine-tuning gives it habits.
  - Move on only when you have examples that show why the simpler step fails.
  - The approaches combine. They're layers, not rivals.
references:
  - {kind: article, title: Building effective agents, url: "https://www.anthropic.com/engineering/building-effective-agents", source: Anthropic Engineering, minutes: 20, why: "The classic argument for the simplest thing that works."}
  - {kind: article, title: "Building a generative AI platform", url: "https://huyenchip.com/2024/07/25/genai-platform.html", source: Chip Huyen, minutes: 35, why: "Starts with one model call and adds each part only when something forces it."}
  - {kind: video, title: "Stop Fine-Tuning to Fix Retrieval Problems", url: "https://www.youtube.com/watch?v=qflLT3SoVbw", source: AI Engineer, minutes: 20, why: "A talk from October 2026 about the most expensive confusion in this lesson."}
interview:
  - q: Your assistant doesn't know about products launched last week. Would you fine-tune it?
    level: beginner
    a: No. That's a missing fact, and facts change. I'd look the products up at the time of the question and put them into the prompt. Fine-tuning would bake in last week's list, cost time for each update, and still not guarantee that the model quotes it correctly. It also can't show where the answer came from.
  - q: When is a small classical model or a rule better than an LLM?
    level: intermediate
    a: When the decision is narrow, the volume is high and I have labelled examples or clear rules. Spam scoring at 50,000 messages a second is a good case. A small classifier costs a fraction and answers in milliseconds. I might use an LLM to label the training data, or to handle the few cases where the small model isn't sure.
---
"We need to fine-tune our own model." You'll hear this sentence in the first meeting of many AI projects. Three months and a lot of money later, the team often finds out that ten lines of instructions would have done it.

There's a sensible order. It goes from cheap to expensive, and you stop as soon as the problem is solved.

## Four approaches, from light to heavy

:::compare
title: What each one is for
tabs:
  - label: "0. No model"
    text: |
      A rule, a search, a form, a small classifier.

      **Fits when** you can write the rule down. "Orders over 50 euros ship free" needs no intelligence.

      **Effort:** hours. Always right, nearly free to run.
  - label: "1. A prompt"
    text: |
      Clear instructions, a few examples, a capable model.

      **Fits when** the model could do the job if someone explained it well. That's more often than you think.

      **Effort:** hours to days.
  - label: "2. Retrieval"
    text: |
      Look up the right information first, and put it into the prompt.

      **Fits when** the answer depends on facts the model can't have: your documents, today's stock, this customer's order.

      **Effort:** days to weeks, plus keeping the data fresh.
  - label: "3. Fine-tuning"
    text: |
      Train an existing model further on your own examples.

      **Fits when** you need a certain *behaviour* that prompts don't reach reliably, or when you want a small, cheap model to do one job as well as a big one.

      **Effort:** weeks, plus the same again whenever the base model changes.
:::

## Facts or habits?

Most wrong choices come from mixing up two problems. Ask which one you have:

- **It doesn't know something.** It never saw your returns policy. No amount of training on style will help. Give it the policy. This is what **retrieval** does.
- **It doesn't behave as you need.** It knows the material, but it writes three paragraphs where you need one line, or doesn't follow your coding style. This is about habits. Try **instructions and examples** first, and **fine-tuning** if they aren't enough.

A comparison helps. Retrieval is an open book on the desk during the exam. Fine-tuning is months of practice before it. You practise to get better at a *skill*. For the phone number of a customer, you use the book.

:::sort
prompt: Is it missing facts, or a habit?
buckets: [Facts, Habit]
items:
  - {text: "It doesn't know this month's prices", into: Facts, why: "They change. Look them up."}
  - {text: "It answers politely, but always in five paragraphs", into: Habit, why: "Start with a clear instruction and two examples of the right length."}
  - {text: "It can't tell which bike the customer bought", into: Facts, why: "That's in the order database."}
  - {text: "It classifies tickets in slightly different words each time", into: Habit, why: "Fix the list of labels with structured output. That's in module 3."}
:::

## Climb only when something pushes you

:::slides
title: How Kite's assistant grew
nodes:
  q: user 0,1.5 Customer
  p: llm 5,1.5 Model | with a prompt
  r: search 5,4 Lookup
  k: db 9,4 Policies, stock
  s: gateway 5,-0.8 Small tuned model
frames:
  - title: "Week 1: only a prompt"
    text: Good instructions and a capable model answer general questions about bikes surprisingly well. The team writes down fifty real questions and checks the answers.
    links: ["q ~> p: which size?", "p ~> q: answer"]
  - title: "Week 2: the failures have a pattern"
    text: Of the wrong answers, most are about stock, prices and the returns policy. The model can't know those.
    links: ["q -> p: is it in stock?"]
    hot: [p]
  - title: "Week 3: add a lookup"
    text: The question now triggers a search, and the facts go into the prompt. Most of the failures disappear.
    links: ["q ~> p: is it in stock?", "p ~> r: search", "r <-> k", "r ~> p: 3 left"]
  - title: "Month 8: one job moves to a small model"
    text: Sorting messages by topic runs 200,000 times a day. The team has thousands of checked examples by now, so a small tuned model takes over that single step, at a fraction of the price.
    links: ["q ~> s: sort by topic", "s ~> p: hard ones", "p <-> r"]
:::

Look at what triggered each step. It was never "we should have retrieval". It was a **pile of failed examples with something in common**. If you can't show ten examples that the current approach gets wrong, you don't have a reason to climb yet.

:::video
youtube_id: qflLT3SoVbw
title: "Stop Fine-Tuning to Fix Retrieval Problems"
channel: AI Engineer
minutes: 20
why: "The title is the message. Watch it before anyone in your team orders training data."
:::

:::quiz
questions:
  - q: "A law firm's assistant must quote the current version of a contract. What does it need most?"
    options: ["Fine-tuning on old contracts", "A larger model", "A higher temperature", "Retrieval of that contract"]
    answer: 4
    why: "The text exists, and it changes. Fetch the current version and quote from it. You can also show the source."
  - q: "You must decide for each of a million transactions whether it's over a limit. What's best?"
    options: ["An LLM with a good prompt", "A fine-tuned small LLM", "A comparison in code", "Retrieval over the transactions"]
    answer: 3
    why: "The rule is exact. A model would be slower, dearer, and now and then wrong."
:::

## The hidden price of each step

The build is the smaller part. Each layer also has to be **kept alive**:

- A **prompt** needs a set of test questions, so that you can change it without fear.
- **Retrieval** needs fresh data, access rights, and its own measurements.
- A **fine-tuned model** ages. When a better base model comes out, you start again: collect, train, test. Teams that skip this end up with a proud, special model that's worse than the standard one everybody can use.

That last point deserves weight. General models have improved so quickly that many fine-tuned ones were overtaken within a year.

:::note
kind: tip
title: A quick test before you build anything
text: "Take twenty real questions. Paste each one into a strong model by hand, together with the facts that a perfect lookup would have found. If the answers are good, you need retrieval and not training. If they are bad even so, improve the instructions first. An afternoon of this can save a quarter."
:::

:::order
prompt: "A manager says: “Let's train our own model for support emails.” What would you do, in which order?"
items:
  - Collect fifty real emails with good answers
  - Try a strong model with clear instructions
  - Group the failures by cause
  - Add a lookup for the missing facts
  - Consider fine-tuning for what's still wrong
why: "Each step produces what the next one needs. And if you do get to training, the collected examples are your training and test data."
:::

:::think
prompt: |
  A hospital wants letters to patients in simple language, always in the same careful style. A prompt with examples gets 90% right. Is this a case for fine-tuning?
answer: |
  Perhaps. It's a habit, not a fact, so it's the right kind of problem. But look at the other 10% first. If the letters are too complicated in *certain* cases, such as lab results, add examples for exactly those. Try a check after writing: a second call that measures the reading level and asks for a simpler version. If that brings you to 97% and a person approves each letter anyway, you're done. Training becomes attractive if the volume is high and the long prompt with all its examples has become expensive, or if the model has to run inside the hospital, where only a smaller one fits.
:::
