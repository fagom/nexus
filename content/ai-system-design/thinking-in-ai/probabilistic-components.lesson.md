---
title: What changes when a component is probabilistic
level: beginner
minutes: 11
summary: A database gives the same answer twice. A language model may not, and that changes how you design everything around it.
outcomes:
  - Name four ways a model differs from an ordinary service
  - Decide where in a system a wrong answer is acceptable
  - Put ordinary code around a model so that mistakes stay small
key_points:
  - A model can be wrong while everything looks healthy. There's no error code for it.
  - Design for a rate of mistakes and not for their absence.
  - Let the model propose, and let ordinary code check and carry out.
  - The cost of a mistake decides how much checking you need.
references:
  - {kind: article, title: What we've learned from a year of building with LLMs, url: "https://applied-llms.org/", source: Applied LLMs, minutes: 45, why: "Six practitioners share what held up in production. The best long read to start with."}
  - {kind: article, title: Common pitfalls when building generative AI applications, url: "https://huyenchip.com/2025/01/16/ai-engineering-pitfalls.html", source: Chip Huyen, minutes: 12, why: "Short, honest and full of mistakes that teams still make."}
  - {kind: article, title: Emerging patterns in building GenAI products, url: "https://martinfowler.com/articles/gen-ai-patterns/", source: Martin Fowler, minutes: 35, why: "Names the building blocks that this course explains one at a time."}
interview:
  - q: How is designing with an LLM different from designing with any other external API?
    level: beginner
    a: An ordinary API either works or fails, and you can see which. A model nearly always answers, and the answer can be wrong in a way that looks right. So status codes and uptime don't tell me about quality. I need evals and sampling for that. Latency and cost also depend on the length of the text, not only on the number of requests, and the same input can give different output.
  - q: Where would you not put a language model?
    level: intermediate
    a: Where exact rules exist and a mistake is expensive, such as calculating an invoice or deciding who may see a document. Ordinary code is cheaper, faster and right every time. I might still use a model at the edge, to turn a customer's sentence into a request that the exact code then handles.
---
An online bicycle shop called Kite adds an assistant to its website. In the demo it's wonderful. In the second week a customer asks about returns, and the assistant promises a refund within 90 days. The policy says 30.

Nothing crashed. The logs are green, the response took two seconds, the status code was 200. By every measure the team had, **the system was healthy while it was wrong**.

This is the main thing that changes when a language model joins your architecture.

## Four differences that matter

You've designed with databases, caches and other people's APIs. A model looks like one more box with an arrow going in and out. It behaves differently in four ways.

:::compare
title: An ordinary service and a model
tabs:
  - label: Being wrong
    text: |
      **Ordinary service:** it fails loudly. You get an error, a timeout, an empty result.

      **Model:** it fails fluently. A wrong answer reads exactly like a right one, so no alert goes off.
  - label: Repeating
    text: |
      **Ordinary service:** the same input gives the same output, and one test proves something.

      **Model:** the same input can give different outputs. One good result proves little. You need a *rate*.
  - label: Cost and time
    text: |
      **Ordinary service:** a request costs roughly the same each time.

      **Model:** cost and time grow with the amount of text. One user with a long document can cost a hundred times more than another.
  - label: Input
    text: |
      **Ordinary service:** data is data, and code is code.

      **Model:** everything is text. An instruction hidden in a customer's email looks like any other instruction.
:::

Notice that none of these is a bug that will be fixed next year. Models get better, and the rate of mistakes falls. It doesn't reach zero, and you won't be told which answer was the wrong one.

## Think in rates

Suppose the assistant answers 95 of 100 questions correctly. Is that good?

You can't say yet. At 10,000 questions a day, it's 500 wrong answers daily. If a wrong answer means "suggested the second-best helmet", that's fine. If it means "promised money we don't owe", it's a crisis.

So two numbers belong together: **how often** it's wrong and **what a mistake costs**.

:::bars
title: Wrong answers a day at 10,000 questions
unit: answers
caption: "The same traffic with different error rates. Even an excellent system makes mistakes every day."
items:
  - {label: "95% right", value: 500}
  - {label: "98% right", value: 200}
  - {label: "99.5% right", value: 50}
:::

:::sort
prompt: How bad is a wrong answer here?
buckets: [Annoying, Expensive]
items:
  - {text: "Suggests tags for a photo", into: Annoying, why: "The user removes the tag and moves on."}
  - {text: "Tells a customer whether a product is safe for a child", into: Expensive, why: "Someone may act on it, and the harm can't be undone."}
  - {text: "Drafts a reply that a support agent edits before sending", into: Annoying, why: "A person sees it first. The draft costs a few seconds."}
  - {text: "Changes a delivery address from a chat message", into: Expensive, why: "It acts by itself, and a parcel goes to the wrong place."}
:::

Look at the third example. The model didn't get better. The **design** made the mistake cheap, because a person looks at it before it has any effect.

## Let the model propose and code decide

This leads to the most useful pattern in the whole course. Don't let the model *do* important things. Let it *suggest* them in a form that ordinary code can check.

:::slides
title: The return request, designed twice
nodes:
  u: user 0,1.5 Customer
  m: llm 4,1.5 Model
  c: guardrail 8,1.5 Return rules | plain code
  d: db 12,1.5 Orders
frames:
  - title: "First version: the model answers alone"
    text: The model read the policy at some point and writes a friendly sentence. Sometimes the sentence says 90 days.
    links: ["u ~> m: can I return this?", "m ~> u: sure, 90 days!"]
  - title: "Second version: the model understands the question"
    text: "Its only job is to turn a messy sentence into a small request: *return, order 5512*. It's very good at that."
    links: ["u ~> m: the red one doesn't fit", "m ~> c: return, order 5512"]
  - title: Code decides
    text: Ordinary code looks up the order date and applies the 30-day rule. It gives the same answer every time, and you can test it.
    links: ["c ~> d: bought when?", "d ~> c: 12 days ago"]
  - title: The model explains
    text: Now it writes a friendly reply around a fact that it didn't have to invent.
    links: ["c ~> m: allowed, until 4 March", "m ~> u: yes, until 4 March"]
:::

Each part does what it's good at. The model handles language, which is endlessly varied. Code handles rules, which must be exact.

:::note
kind: insight
title: A question to ask of every box
text: "“What happens if this is wrong and nobody notices?” Ask it for each place where a model's output goes. If the answer worries you, add a check, a person, or a way to undo it."
:::

:::quiz
questions:
  - q: "Your dashboard shows 99.9% uptime and an average response of 1.8 seconds. What do you know about the quality of the answers?"
    options: ["They are good", "They are 99.9% correct", "They are fast, so they are probably short and correct", "Nothing at all"]
    answer: 4
    why: "Uptime and speed say that the model answered. Whether it was right needs its own measurement, and a later module shows how."
  - q: "You tested the prompt once and it worked. What have you shown?"
    options: ["That it works", "That it works 100% of the time", "That it can work", "That the model is good enough"]
    answer: 3
    why: "One run shows what is possible. Try it twenty times, with different questions, and you'll begin to know how often it happens."
:::

## What stays the same

Don't throw away what you know. An AI system is still a system. It needs timeouts, retries, queues, access control, logs and a plan for the day a provider is down. In most real designs the model is **one box out of ten**, and the other nine decide whether it's any good.

What you add are a few new habits: measuring quality, counting tokens, checking output, and treating text from outside with suspicion. The rest of this course goes through them one at a time.

:::think
prompt: |
  Kite wants the assistant to give discounts to unhappy customers: “up to 20%, when it seems right”. How would you design that?
answer: |
  “When it seems right” is a judgement, and the model may propose it. The limits are rules and belong in code. So the model calls something like `offer_discount(order, percent, reason)`, and code checks: at most 20%, once per customer, not on sale items, and a daily total for the whole shop. Above a small amount, a person approves it. All offers are logged with their reason, so someone can read a sample each week. You should also expect customers to find out that complaining works, and to tell their friends. The daily total protects you while you're finding that out.
:::
