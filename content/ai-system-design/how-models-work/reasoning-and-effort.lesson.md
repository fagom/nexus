---
title: Reasoning models and effort
level: beginner
minutes: 12
summary: Some models think before they answer. When that is worth the wait and the money, and how to set the dial.
outcomes:
  - Explain what happens while a model is thinking
  - Choose an effort level for a task
  - Estimate what thinking adds to time and cost
key_points:
  - Thinking is text the model writes for itself before the answer. You pay for it like output.
  - It helps with problems that have several steps, and adds little to simple ones.
  - Effort is a dial. Tune it for each kind of request with your own tests.
  - Tell the model the goal. Don't prescribe each step of its thinking.
references:
  - {kind: article, title: Understanding reasoning LLMs, url: "https://magazine.sebastianraschka.com/p/understanding-reasoning-llms", source: Sebastian Raschka, minutes: 25, why: "How these models are made, with clear diagrams and honest limits."}
  - {kind: article, title: Why we think, url: "https://lilianweng.github.io/posts/2025-05-01-thinking/", source: Lilian Weng, minutes: 40, why: "A deep survey of why extra thinking time helps at all."}
  - {kind: docs, title: Effort, url: "https://platform.claude.com/docs/en/build-with-claude/effort", source: Claude docs, minutes: 8, why: "One provider's dial, with advice for each level."}
interview:
  - q: When would you turn the effort down?
    level: intermediate
    a: When the task is simple, the volume is high or somebody is waiting, such as sorting messages, extracting fields or a quick reply in a chat. I'd run my test set at each level and take the lowest one that keeps the quality. Often it makes no difference for easy requests and a large one for hard ones, so I might route them separately.
  - q: Can you show users the model's reasoning as an explanation of the decision?
    level: advanced
    a: I wouldn't. The text is useful for the model, but it isn't a faithful record of how the answer came about, and providers usually show only a summary or nothing. For a decision that must be explained, I'd ask for the reasons as part of the answer, tied to facts from the input, and check those facts.
deeper: [llms/reasoning-models]
---
*"A bat and a ball cost \$1.10. The bat costs one dollar more than the ball. What does the ball cost?"*

Most people's first thought is ten cents. Take five seconds longer and you'll see that this can't be right. The ball costs five.

Models have the same problem. Answering at once, they go with what sounds right. If you let them **think first**, they do much better. Today most strong models can do this, and you decide how much.

## What thinking is

You know from the earlier lessons how a model writes: one token after another, each based on what's already there. So if it has to give the answer in the first word, it must do all the work in a single step.

Thinking gives it paper. Before the answer, it writes notes to itself: *try 10 cents, then the bat is 1.10, together 1.20, too much…* Each note is then there for the next step to build on. At the end it writes the answer that you see.

:::slides
title: With and without paper
nodes:
  q: user 0,1.5 Question
  m: llm 4.4,1.5 Model
  n: note 4.4,4.2 Its notes
  a: doc 9,1.5 Answer
frames:
  - title: Without thinking
    text: The first word of the answer is already the decision. What sounds likely wins.
    links: ["q ~> m: what does the ball cost?", "m ~> a: 10 cents"]
  - title: "With thinking: a first attempt"
    text: The model writes down an idea and checks it. It doesn't add up.
    links: ["q -> m", "m ~> n: try 10… total 1.20, no"]
  - title: A second attempt
    text: It tries another way. The notes contain the failed attempt too, so it won't repeat it.
    links: ["n ~> m: x + (x + 1) = 1.10", "m -> n"]
  - title: Then the answer
    text: You see one short sentence. Behind it are perhaps 300 tokens of notes, which you waited for and paid for.
    links: ["m ~> a: 5 cents"]
:::

The notes are usually hidden. Providers show a summary or nothing at all. But they count as **output tokens**, the expensive kind.

## What it costs

:::bars
title: Tokens written for one short answer
unit: tokens
caption: "An example with typical proportions. The visible answer is the same length each time."
items:
  - {label: "No thinking", value: 80, note: "Only the answer"}
  - {label: "A little", value: 400}
  - {label: "A lot", value: 3000, note: "2,920 of them are notes"}
:::

At 80 tokens per second, 3,000 tokens take 37 seconds. For a hard bug that's nothing. For "where is my parcel?" it's an eternity.

:::sort
prompt: Is it worth a lot of thinking?
buckets: ["Yes", "No"]
items:
  - {text: "Find out why a payment is sometimes booked twice", into: "Yes", why: "Several causes are possible, and each needs to be followed through."}
  - {text: "Translate “add to basket” into Spanish", into: "No", why: "There's nothing to work out."}
  - {text: "Plan the order in which 14 database tables are migrated", into: "Yes", why: "The steps depend on each other."}
  - {text: "Pick the topic of a support message from a list of six", into: "No", why: "One look is enough. And it runs 200,000 times a day."}
:::

## The dial

Early reasoning models had a switch, on or off. Then came a budget in tokens. Most current ones have an **effort level**, such as low, medium, high and more, and the model itself decides how much a given question needs. At medium, it will think briefly about an easy question and longer about a hard one.

Two pieces of advice save most of the money:

**Start in the middle.** The highest level isn't "the best quality". Beyond a certain point the model goes over the same ground again, and results hardly improve.

**Set it for each kind of request.** Your product has several: sorting, answering, investigating. Each gets its own level. A single setting for all of them is either too expensive or too weak.

:::order
prompt: How do you find the right effort for a new feature?
items:
  - Collect 30 to 50 real requests with a way to judge the answers
  - Run them at the middle level
  - Run them one level lower and one higher
  - Compare quality, waiting time and cost
  - Choose the lowest level where the quality holds
why: "You'll be surprised in both directions. Some tasks that look hard need little, and some that look easy have a trap."
:::

## How to talk to a model that thinks

Older advice said: write "think step by step" and spell out each step. With reasoning models this is mostly out of date. They have their own way of working, learned in training, and your prescribed steps can be worse than theirs.

What helps now:

- Say **what** you want, and what a good result looks like. Leave the *how* open.
- Give the **limits**: what must not change, which case matters most.
- Tell it how to **check** itself: "the total must equal the invoice".

:::quiz
questions:
  - q: "Your assistant takes 25 seconds to answer “what are your opening hours?”. What do you check first?"
    options: ["The effort level for simple questions", "The database", "The length of the instructions", "The internet connection"]
    answer: 1
    why: "It's probably thinking hard about something trivial. Lower the effort, or route simple questions to a quick model."
  - q: "Why does a model get better when it writes notes for itself?"
    options: ["The notes are checked by a person", "It searches the web meanwhile", "Each step can build on written results and doesn't have to do everything at once", "It uses a larger model for notes"]
    answer: 3
    why: "It's the difference between mental arithmetic and arithmetic on paper."
:::

:::note
kind: warning
title: The notes are not a confession
text: "It's tempting to read the thinking as an honest protocol of how the decision was made. Research has shown that it often isn't. Models leave out what influenced them. Use it to find ideas when debugging, and never as evidence in front of a customer or an auditor."
:::

## Where it sits in a design

Thinking is a resource, like memory or processors, and you decide where to spend it. A common arrangement: a quick model without much thought handles the many simple requests, and passes on the few hard ones to a strong model with high effort. The user of the hard question is told that it will take a moment, and gets a good answer instead of a quick one.

:::think
prompt: |
  You're building a tool that checks rental contracts for unusual clauses. Users upload a file and wait. How would you use thinking here, and how would you handle the waiting time?
answer: |
  Finding a clause and judging it are different jobs. A quick pass at low effort can go through the contract section by section and mark anything that differs from the usual, and these passes can run at the same time. The few marked places then go to a careful pass at high effort, with the clause, its surroundings and the relevant rule. So you spend the thinking where it matters. For the user, show progress that is real: “14 sections read, 3 need a closer look”, and show the first results while the rest is still running. People wait patiently for a minute if they can see something happening. And as contracts have consequences, say clearly that a lawyer should look at the marked clauses.
:::
