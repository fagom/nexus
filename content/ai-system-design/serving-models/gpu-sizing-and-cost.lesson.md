---
title: GPU sizing and cost
level: advanced
minutes: 13
summary: How many GPUs do you need, what does a token cost you, and when is renting an API the better deal? One calculation answers all three.
outcomes:
  - Estimate the memory and the number of GPUs for a model
  - Calculate your own price per million tokens
  - Compare operating a model yourself with an API
key_points:
  - First check whether it fits, then whether it's fast enough.
  - The price per token depends above all on how busy your GPUs are.
  - An idle GPU costs as much as a busy one. APIs charge only for what you use.
  - Good reasons for your own operation are data protection, special models and a high, steady load.
references:
  - {kind: article, title: LLM inference performance engineering best practices, url: "https://www.databricks.com/blog/llm-inference-performance-engineering-best-practices", source: Databricks, minutes: 18, why: "Which hardware numbers matter, with measurements."}
  - {kind: docs, title: "The LLM Engineer's Almanac", url: "https://modal.com/llm-almanac/advisor", source: Modal, minutes: 10, why: "Choose a model and a length, and see measured speeds for several engines."}
  - {kind: video, title: "Deep dive on LLM Inference at Scale", url: "https://www.youtube.com/watch?v=y2W4FNAuPEA", source: AI Engineer, minutes: 88, why: "A long workshop that brings together everything in this module. September 2026."}
interview:
  - q: How many GPUs do you need to serve a 70B model to 200 concurrent users?
    level: advanced
    a: First the memory. In 8 bits the weights take 70 GB. With an average of 4,000 tokens per user and 320 KB per token, a cache needs 1.3 GB, so 200 users need about 260 GB. Together that's 330 GB, plus reserves about 400. With 80 GB cards that's at least five, practically two groups of four. Then the speed. 200 users at 30 tokens a second are 6,000 tokens a second, and I'd measure whether the two groups manage that. Then I add one group in case of failure. I'd also ask whether "200 concurrent" means people logged in or requests running, since that's often a factor of ten.
  - q: Your management wants to replace the API with your own GPUs to save money. What do you calculate?
    level: advanced
    a: Our token volume over the day, because utilisation decides. A GPU costs the same at night. Then the price per million at realistic utilisation, perhaps 30 to 40%, including reserves, and the people who run it. I compare that with the API including its cache discounts. And I check quality, since an open model that needs two attempts isn't cheaper. For small or uneven loads the API nearly always wins.
deeper: [inference/gpu-memory-cost]
---
"Can't we run this ourselves? There are such good open models." The question comes up in every company. The honest answer is a calculation, and it takes ten minutes.

## Step 1: does it fit?

Two things have to fit into the memory of the GPUs: the **weights** and the **caches** of everyone who's using it at the same time. You already know both formulas.

- **Weights:** number of parameters × bytes for each. 70 billion × 1 byte (8 bits) = **70 GB**.
- **Cache:** tokens × size for each token. With 4,000 tokens for each user and 320 KB = **1.3 GB for each user**.
- Plus a reserve of 10 to 20%.

:::slides
title: 70 billion parameters for 100 users
nodes:
  w: model 0,0 Weights | 70 GB
  c: cache 0,3 Caches | 100 × 1.3 GB
  s: service 5,1.5 Sum | about 230 GB
  g: gpu 10,1.5 GPUs with 80 GB
frames:
  - title: The weights
    text: With 16 bits it would be 140 GB, and with 8 bits it's 70. The choice of format is the first big lever.
    links: ["w ~> s: 70 GB"]
  - title: The caches
    text: For a hundred users at the same time, they need more space than the model itself.
    links: ["w -> s", "c ~> s: 130 GB"]
  - title: With a reserve
    text: 200 GB plus 15% is about 230 GB.
    links: ["w -> s", "c -> s"]
    hot: [s]
  - title: Rounded up to whole cards
    text: Three cards would be just enough. In practice you take four, because the model is divided evenly among them, and two or four are easier than three.
    links: ["s ~> g: 4 cards"]
:::

Be careful with "100 users at the same time". People read, think and type. Of 1,000 who are logged in, perhaps 50 have a running request. Measure this. A mistake here is quickly a factor of ten.

## Step 2: is it fast enough?

Now the speed. 100 users × 30 tokens a second = 3,000 tokens a second. Can your four cards do that? There are rough formulas, but they lie. The only reliable answer is a **measurement** with your model, your lengths and your time targets.

And plan for failure. If one group breaks down, the others must be able to cope. So the smallest serious size is two groups.

:::quiz
questions:
  - q: "Your model just fits, with 2 GB left over. What will you notice in operation?"
    options: ["Nothing, it fits", "The answers get worse", "The GPU overheats", "Only one or two users can be served at a time"]
    answer: 4
    why: "Without room for caches, there's no batching. The machine is full and does hardly anything. “It fits” isn't enough."
  - q: "5,000 employees are to use a chat. How many run at the same moment, roughly?"
    options: ["5,000", "Rather 50 to 150", "About 2,500", "Exactly 1"]
    answer: 2
    why: "Not everyone's there, and most of them are reading or typing. Estimate, and then measure as soon as possible."
:::

## Step 3: what does a token cost?

A GPU costs money by the hour, whether it's working or not. So:

> **price per million tokens = cost per hour ÷ tokens per hour × 1,000,000**

Suppose your four cards cost \$10 an hour together and manage 3,000 tokens a second. That's 10.8 million an hour, or **\$0.93 per million**. That looks great compared with an API at \$10.

But 3,000 tokens a second is the *maximum*. At night it's quiet, and at the weekend too. And this changes everything:

:::bars
title: Your own price per million tokens, by utilisation
unit: $
caption: "Four cards at $10 an hour together, at most 3,000 tokens a second. Only the hardware, without staff."
items:
  - {label: "100% busy", value: 0.93}
  - {label: "50%", value: 1.85}
  - {label: "20%", value: 4.63}
  - {label: "5%", value: 18.52}
:::

**Utilisation is the most important number in the whole calculation.** An internal tool with office hours often reaches 10 to 20%. The API provider has customers in all time zones and fills its machines around the clock. That's why it can be cheaper than you, although it wants to earn something.

Then there's what's not on the bill for the hardware: people who look after it, updates, on-call duty, test environments, reserves.

:::compare
title: API or your own operation?
tabs:
  - label: The API
    text: |
      **Good for** the start, for uneven load, and if you need the best models.

      You pay for what you use. Tomorrow you can switch to a better model.
  - label: Rented GPUs by the second
    text: |
      In between: your own model, but machines that start when needed and disappear afterwards.

      **Good for** special models with changing load. Starting takes a while, since the weights have to be loaded.
  - label: Your own operation
    text: |
      **Good for** a high and steady load, strict data protection, or models that you've trained yourself.

      You control everything, and you're responsible for everything.
:::

:::sort
prompt: What would you recommend?
buckets: [API, Own operation]
items:
  - {text: "A start-up with 2,000 requests a day", into: API, why: "A GPU would be idle 98% of the time."}
  - {text: "A clinic whose data mustn't leave the building", into: Own operation, why: "The price isn't the question here."}
  - {text: "Labelling 500 million records, day and night", into: Own operation, why: "A small model, always busy. Ideal conditions."}
  - {text: "A chat whose quality decides about sales", into: API, why: "The strongest models are mostly only available there."}
:::

## Scaling up and down

If the load varies, you'd like to add and remove machines. With web servers that takes seconds. Here, tens to hundreds of gigabytes of weights must first be loaded, and that takes **minutes**.

So you can't react to a peak that's already there. What helps:

- a **reserve** that absorbs the first minutes
- **foresight:** at 8 o'clock in the morning, it'll get busy, as it does every day
- a **queue** and polite waiting for work that has time
- an **API as an overflow** for the peaks

As a signal for scaling, don't use the GPU's load, which is nearly always high. Use the **length of the queue** and the free space for caches.

:::order
prompt: “How many GPUs do we need?” Work it out in order.
items:
  - Measure or estimate how many requests run at the same time, and how long they are
  - Work out the memory for weights and caches
  - Measure the speed with real lengths
  - Add reserves for failure and peaks
  - Calculate the price at realistic utilisation and compare it with an API
why: "The last step sometimes leads to the answer “none at all”. That's a perfectly good result."
:::

:::note
kind: tip
title: Prices fall
text: "Before you sign a contract for three years, look back three years. The price for the same quality has fallen dramatically each year. Your own hardware keeps its price, and the API doesn't. So keep contracts short and your design movable."
:::

:::think
prompt: |
  Your calculation shows: API $30,000 a month, your own operation $18,000 at the hoped-for utilisation of 40%. Your manager is delighted. Which questions do you still ask?
answer: |
  Where do the 40% come from? If it turns out to be 20%, it costs just as much hardware for half the use, and you're above the API's price. Who's looking after it? Half a position for operation and on-call duty is quickly $8,000 a month, and the advantage has nearly gone. Is the open model just as good for your tasks, with your tests? If it needs more attempts, you need more tokens. Has the API side been optimised at all? With caching and a smaller model for the simple cases, the $30,000 might become $15,000, without a single GPU. And what happens in a year, when a better model comes out that needs twice the memory? If you still want to do it after all these answers, you have a good reason. Often it isn't the price, but control over data and model.
:::
