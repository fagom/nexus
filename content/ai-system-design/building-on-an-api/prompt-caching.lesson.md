---
title: Prompt caching
level: intermediate
minutes: 12
summary: Most of what you send, you've sent before. How to pay a tenth of the price or less for it, and why it so often fails by accident.
outcomes:
  - Explain what is cached and when it's found again
  - Order a prompt so that the cache works
  - Find out why a cache isn't being used
key_points:
  - The cache keeps the processed beginning of a prompt, not the answer.
  - It matches from the first token on. One early difference makes everything after it new.
  - Put stable things first and changing things last. Only ever add to the end.
  - Watch the hit rate like any other important number.
references:
  - {kind: docs, title: Prompt caching, url: "https://platform.claude.com/docs/en/build-with-claude/prompt-caching", source: Claude docs, minutes: 20, why: "Prices, durations, minimum lengths, and a table of what makes a cache invalid."}
  - {kind: article, title: "Context engineering for AI agents: lessons from building Manus", url: "https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus", source: Manus, minutes: 14, why: "A team that calls the hit rate its most important number explains how it is kept high."}
  - {kind: video, title: "Without Caching, Your AI Agent Costs 10x More", url: "https://www.youtube.com/watch?v=prGP0huECPo", source: AI Engineer, minutes: 19, why: "Measurements across providers, from November 2026."}
interview:
  - q: Your cache hit rate drops from 85% to 10% after a release. Where do you look?
    level: advanced
    a: At what changed near the beginning of the prompt. The classic causes are a timestamp or a user name in the first lines, tools that are now listed in a changing order, JSON whose keys are not sorted, or a new model version, since caches belong to one model. I'd compare the raw text of two requests in a row and look for the first character that differs. Everything after it is lost.
  - q: What is the difference between prompt caching and caching answers?
    level: intermediate
    a: Prompt caching stores the model's work on the beginning of the input. The model still writes a fresh answer, so it is safe, and different questions benefit from it. Caching answers returns an old answer for the same or a similar question. That saves everything, but the answer may be out of date, or belong to someone else, or not quite fit. I use the first nearly always and the second only for public, stable questions.
---
A coding agent makes sixty calls for one task. In each call it sends the instructions, the list of tools, and everything that has happened so far. In the lesson on estimating we worked it out: about \$8 for the task, nearly all of it for **reading the same text over and over**.

With caching, the same task costs less than \$1. No other change in this course saves so much for so little work.

## What is kept

Before a model writes its first word, it processes the entire prompt. That's a lot of work, and the result is a big pile of intermediate values. If the next request **begins with the same text**, the result for that part is the same as well. So the provider keeps it for a few minutes and continues from there.

:::slides
title: The second request is cheaper
nodes:
  r1: doc 0,0 Request 1
  r2: doc 0,3.4 Request 2
  m: llm 5,1.7 Model
  c: cache 10,1.7 Cache
frames:
  - title: The first time, everything is new
    text: "10,000 tokens of instructions and tools, plus a question. The model processes it all, and the beginning is stored. Writing to the cache costs a little more than normal input."
    links: ["r1 ~> m: 10,000 and a question", "m ~> c: store the 10,000"]
  - title: The second time, the beginning is found
    text: "The same 10,000 tokens and another question. The model fetches the finished part and processes only the question."
    links: ["r2 ~> m: same start, new question", "c ~> m: 10,000 are ready"]
  - title: Cheaper and faster
    text: Cached tokens cost a tenth of the normal price or even less. And the first word comes sooner, because there's less to read.
    links: ["m ~> r2: answer"]
:::

Note what is *not* kept: the answer. The model writes a new one each time. So there's no risk of a wrong or outdated reply, and that makes this kind of cache so pleasant.

:::bars
title: Price for a million input tokens
unit: $
caption: "Claude Sonnet 5.6 in December 2026. Other providers have similar proportions."
items:
  - {label: "Normal", value: 2.0}
  - {label: "Write to cache (5 min)", value: 2.5}
  - {label: "Read from cache", value: 0.1}
:::

Writing costs a quarter more, and reading a twentieth. So it already pays off **the second time** a beginning is used.

## The one rule: from the start, without a gap

The cache compares your prompt with the stored one **from the first token on**. As long as they're the same, it's a hit. At the first difference it ends, and everything after that point is processed anew, even if it's identical again further down.

:::compare
title: The same content, two orders
tabs:
  - label: Bad
    text: |
      ```text
      It is 14:03:22 on 25 December.      ← different each time
      You are Kite's assistant…           ← new again
      [8,000 tokens of rules and tools]   ← new again
      Question: …
      ```

      The clock in the first line makes the entire prompt new. **Every time.**
  - label: Good
    text: |
      ```text
      You are Kite's assistant…           ← cached
      [8,000 tokens of rules and tools]   ← cached
      Today is 25 December.               ← new
      Question: …                         ← new
      ```

      The same information. Only the last few tokens are new.
:::

So order your prompt by **how often a part changes**: first what's the same for everybody, then what's the same for this user, then what's the same in this conversation, and last the new message.

Conversations and agents fit this perfectly, as long as you only **add at the end**. The moment you change something in the middle, such as removing an old message or shortening an old result, everything behind it is new.

:::sort
prompt: What does this do to the cache?
buckets: [Harmless, Breaks it]
items:
  - {text: "Add the user's new message at the end", into: Harmless, why: "Everything before it stays the same."}
  - {text: "Greet the user by name in the first line", into: Breaks it, why: "Now each user has a prompt of their own, from line one. Put the name further down."}
  - {text: "Add a tool in the middle of a task", into: Breaks it, why: "The tools stand at the very beginning, so everything after them is new."}
  - {text: "Put the current date after the rules", into: Harmless, why: "The long part in front of it isn't touched."}
:::

:::quiz
questions:
  - q: "Your prompt has 9,000 fixed tokens, and then the user's question. You add the current time in the first line. What happens to the cost of input?"
    options: ["It rises to about ten times or more", "It rises by a few tokens", "It falls", "It stays the same"]
    answer: 1
    why: "Before, 9,000 tokens were read cheaply. Now all of them are new with each request. One small line, a very different bill."
  - q: "Two customers ask different questions with the same instructions in front. Can both use the same cached beginning?"
    options: ["No, caches belong to one user", "Only if the questions are similar", "Only within one conversation", "Yes, the beginning is identical, and that's all that matters"]
    answer: 4
    why: "Within your own account, that's the main benefit for an assistant with long instructions. Providers don't share caches between customers of theirs."
:::

## Where it goes wrong

Cache problems are silent. Nothing breaks. You just pay ten times more. The usual suspects:

- **Something that changes, near the top:** a time, a random ID, a name.
- **An unstable order:** tools or JSON fields come out in a different order each time. Sort them.
- **Too short:** below a minimum length, often around a thousand tokens or more, nothing is cached at all.
- **Too long ago:** after about five minutes without use, it's deleted. Some providers offer an hour for a higher price. Each use starts the clock again.
- **Another model:** each model has its own cache. If you switch models in the middle of a conversation, you start from zero.

Every response tells you how many tokens came from the cache. **Put that number on your dashboard.** For a chat or an agent you should see 80% and more. An alert when it drops will pay for itself.

:::video
youtube_id: prGP0huECPo
title: "Without Caching, Your AI Agent Costs 10x More"
channel: AI Engineer
minutes: 19
why: "George Cameron of Artificial Analysis shows how much the results differ between providers and between ways of building an agent."
:::

:::note
kind: insight
title: Caching shapes architecture
text: "It's a reason to keep one long conversation with one model, and not to pass it around. It's a reason to give sub-tasks their own small context, and to shorten a history rarely and thoroughly, rather than a little with each step. You'll meet these ideas again in the lessons on routing and context."
:::

:::order
prompt: Order these parts of a prompt so that the cache works best.
items:
  - The tools and general instructions
  - The company's rules for this product
  - Information about this customer
  - The conversation so far
  - The new message
why: "From “the same for everyone” to “only now”. Each level can be reused by as many requests as possible."
:::

:::think
prompt: |
  An agent's context is full after 40 steps. A colleague suggests removing the oldest message with every further step, so that it always just fits. What does that do to your costs, and what's better?
answer: |
  It's about the worst thing for the cache. Removing the oldest message changes the text near the beginning, so everything after it is new. From step 40 on, you pay the full price for a full context with every single step. It's better to shorten **rarely and by a lot**: when the context is nearly full, summarise the older half once and continue from there. That one step is expensive, because everything is new. But the next thirty steps are cheap again, since you're only adding. The information is also in better shape, because a summary keeps what matters, while cutting off the oldest part throws away the original task.
:::
