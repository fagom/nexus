---
title: The electricity bill
level: advanced
minutes: 11
summary: "The bill's high. Before you unscrew light bulbs, find out what's running: it's the old fridge. With LLMs it's usually the input that's sent anew each time. How to calculate it, and in what order to save."
outcomes:
  - Calculate the cost of a request
  - Know the effect of prompt caching
  - Read p50, p95 and p99 correctly
  - Choose the measure with the greatest effect
key_points:
  - Input × price + output × price, per call. Agents make many calls.
  - With agents the repeated input is the largest item. So caching first.
  - Count cost per solved task, not per call.
  - The average hides the slow ones. Look at p95.
  - Long answers take long. Shorter output is cheaper AND faster.
references:
  - {kind: docs, title: "Prompt caching", url: "https://platform.claude.com/docs/en/build-with-claude/prompt-caching", source: Anthropic, minutes: 15, why: "Rules, prices and typical reasons why the cache doesn't take effect."}
  - {kind: docs, title: "Token and cost tracking", url: "https://langfuse.com/docs/observability/features/token-and-cost-tracking", source: Langfuse, minutes: 8, why: "How costs per trace come about, and how to store your own prices."}
  - {kind: video, title: "How NOT to Measure Latency", url: "https://www.infoq.com/presentations/latency-response-time/", source: "Gil Tene, InfoQ", minutes: 42, why: "Why averages of response times are misleading."}
interview:
  - q: Your agent's too expensive. How do you proceed?
    level: intermediate
    a: "Measure first, per feature and per step, separately for input, cached input and output. With agents it's mostly the input, because the history's sent again each round. So first prompt caching, that changes nothing in quality. Then smaller tool results and fewer rounds. Then shorter output. Only then a smaller model or less effort for the simple steps, and that with evals, because it can cost quality. I compare the cost per solved task."
  - q: Why p95 and not the average?
    level: beginner
    a: "Response times have a long tail. The average can be 2 seconds, although every twentieth takes 15. And someone with a session of 20 requests most probably meets at least one of the slowest five percent. So I set targets on p95 or p99, and look at these cases individually in the trace."
---
The electricity bill is twice as high. The first reaction: "Always turn off the lights!" Then somebody measures. The lamps: 4%. **The old fridge in the cellar: 45%.** It runs day and night and nobody thinks of it.

With LLM applications there's a fridge like that too.

## The calculation

```python
def cost_usd(fresh_in: int, cached_in: int, out: int,
             price_in=2.00, price_cached=0.10, price_out=10.00) -> float:
    """Prices per million tokens. Check them on the provider's page."""
    return (fresh_in * price_in + cached_in * price_cached + out * price_out) / 1_000_000

round(cost_usd(6_000, 0, 500), 4)          # 0.017
```

(Example prices of Claude Sonnet 5.6, December 2026. Writing to the cache costs a surcharge, left out here.)

1.7 cents. Sounds like nothing. But an agent doesn't make **one** call:

:::slides
title: An agent with 15 rounds
frames:
  - title: "Round 1"
    text: "6,000 tokens: system prompt, tool descriptions, question."
    viz:
      - {type: array, title: "input per round (thousands)", values: [6], tones: {0: blue}}
  - title: "Each round adds 2,000"
    text: "Tool results, answers. And **everything before it is sent again**."
    viz:
      - {type: array, title: "input per round (thousands)", values: [6, 8, 10, 12, 14], tones: {0: blue, 1: amber, 2: amber, 3: amber, 4: amber}}
  - title: "Round 15"
    text: "34,000. In total **300,000** tokens of input, of which only 34,000 were really new. That's the fridge."
    viz:
      - {type: array, title: "input per round (thousands)", values: [6, 8, 10, "…", 30, 32, 34], tones: {6: bad, 5: bad, 4: bad}}
:::

```python
rounds = [6_000 + 2_000 * i for i in range(15)]
sum(rounds)                                          # 300000
without = cost_usd(sum(rounds), 0, 15 * 300)
fresh = rounds[0] + 14 * 2_000                       # everything only once
with_cache = cost_usd(fresh, sum(rounds) - fresh, 15 * 300)
round(without, 3), round(with_cache, 3)              # (0.645, 0.14)
```

:::bars
title: The same task
unit: "US cents"
caption: "Calculated, without the surcharge for writing to the cache. Output is only 4.5 cents of it."
items:
  - {label: "Without cache", value: 64.5}
  - {label: "With prompt caching", value: 14}
:::

## Prompt caching: first, because it costs no quality

The provider remembers the **beginning** of your request. If the next one begins exactly the same way, it reads the beginning from the cache, for a fraction of the price and faster.

"Exactly the same" is meant literally:

:::sort
prompt: Does it break the cache?
buckets: [Breaks it, Harmless]
items:
  - {text: "\"It's 14:32:07\" at the very top of the system prompt", into: Breaks it, why: "The first difference invalidates everything after it. Put the time at the end."}
  - {text: "Append a new question at the end", into: Harmless, why: "The beginning stays the same."}
  - {text: "Tools in a different order each time", into: Breaks it, why: "Tools come before the system prompt. Sort them."}
  - {text: "Shorten an old message in the middle", into: Breaks it, why: "Everything from there on is new. So rarely, and then a lot at once."}
:::

Check whether it works: `usage_metadata["input_token_details"]["cache_read"]` must grow from round to round. If it's 0, something at the front is changing.

:::quiz
questions:
  - q: "Model A costs a third of B per call. But A solves only 60% of the tasks, B 95%. The rest goes to a person, at ₹80 each. What's cheaper?"
    options: ["It depends on what a failed case costs. With a person at ₹80, almost certainly B", "A, always", "Both the same", "Can't be calculated"]
    answer: 1
    why: "100 cases: A leaves 40 × ₹80 = ₹3,200, B 5 × ₹80 = ₹400. The model costs are small change in comparison. Count per **solved task**."
  - q: "Average 2 s, p95 14 s. A user asks 20 questions. How probable is at least one of over 14 s?"
    options: ["5%", "20%", "100%", "About 64%"]
    answer: 4
    why: "1 − 0.95²⁰ ≈ 0.64. So the \"rare\" five percent hit most users who use you a lot."
:::

## Time

```python
import numpy as np
rng = np.random.default_rng(0)
ms = np.concatenate([rng.normal(1200, 200, 950), rng.normal(14000, 2000, 50)])
ms.mean().round(), np.percentile(ms, [50, 95, 99]).round()
```

:::compare
title: Where does the time go?
tabs:
  - label: Until the first word
    text: |
      Reading the input, waiting in the queue, thinking. Helps: caching, less input, less effort. For the feeling this is the most important number.
  - label: Writing
    text: |
      Word after word. **Twice as long an answer takes about twice as long.** Helps: shorter answers, a faster model, streaming (doesn't make it shorter, but bearable).
  - label: Rounds
    text: |
      15 calls one after the other. Helps: tools that do more at once, several calls in parallel, or a fixed run instead of an agent.
  - label: Your tools
    text: |
      Surprisingly often it isn't the model at all, but a database query without an index. The trace shows it.
:::

:::order
prompt: "Saving, in the order in which it hurts least"
items:
  - "Measure: which feature, which step, input or output?"
  - "Prompt caching"
  - "Shorten tool results (20 rows instead of 2,000)"
  - "Fewer rounds, shorter answers"
  - "Batch for everything that isn't urgent"
  - "Less effort or a smaller model, checked with evals"
why: "The first four usually cost no quality, some even improve it. Only the last is a real trade-off, and it's the one that most people begin with."
:::

:::note
kind: tip
title: A limit for each user
text: "A script that calls your bot in a loop costs hundreds of euros in one night. So: a budget per user and day, a maximum number of rounds per task, and an alarm if today's costs are twice those of a week ago."
:::

:::video
youtube_id: u57EnkQaUTY
title: "What is Prompt Caching? Optimize LLM Latency with AI Transformers"
channel: IBM Technology
minutes: 9
why: "Explains what's being cached there, and why the order in the prompt matters."
:::

:::think
prompt: |
  Your bill: $9,000 a month. Broken down: 70% input, 10% cached input, 20% output. 80% of the cost comes from one feature, "document chat": users upload PDFs of 100 pages and ask an average of 6 questions. What do you do first, and roughly what does it bring?
answer: |
  Here with every question the whole document is sent again: 6 × 100 pages. That's the fridge.

  **First: cache the document.** Put it at the front, the question at the end. The first question pays in full (plus a surcharge for writing), the next five read from the cache for a fraction.

  Rough calculation for the document part: without a cache 6 units. With: 1.25 (writing) + 5 × 0.05 = 1.5. So about **a quarter**. Of the $9,000, some $5,000 are this feature's input. That leaves about $1,300. Saving: around **$3,700 a month**, for one day of work and without a single worse answer.

  Do check: do the six questions come within the lifetime of the cache (by default a few minutes, longer for a surcharge)? If people read for half an hour in between, it has expired. You can see that in the traces: the intervals between questions in a session.

  Only then think about: is it necessary to send all 100 pages (retrieval)? This saves more, but can miss passages. And a smaller model? With evals.

  What you don't do: shorten the answers first. They're 20% in total, and it's the only thing the user sees.
:::
