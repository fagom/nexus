## 1
### Count: `usage_metadata`

Think of your **monthly electricity bill**. If you only see the total, ₹4,200, you can't tell whether the air-conditioner, the geyser or a forgotten pump caused it. A smart meter that lists **units used by each appliance** changes everything: you find the geyser that runs all night and fix that, instead of switching off lights. Language-model applications are billed by **usage**, and the first step to controlling the bill is a meter on every call. That meter is the **token count** that every model reply carries.

The caption: *"Every reply reports tokens."* The picture shows one box: `calls`.

### Tokens, again, briefly

A **token** is a chunk of text the model reads or writes, roughly three-quarters of an English word (more for code, other languages and numbers). Providers bill per token, with **input tokens** (what you send: system prompt, history, retrieved text, question) and **output tokens** (what the model generates) priced separately, output usually several times higher. Latency also depends on tokens: reading a long input takes time, and every output token is generated one after another.

### Where the counts live

Every model reply (an `AIMessage`) has a field `usage_metadata`:

```python
reply = model.invoke(history)
print(reply.usage_metadata)
# {'input_tokens': 62, 'output_tokens': 3, 'total_tokens': 65}
```

(With real providers, it may also include details such as cached tokens and reasoning tokens.) Streaming responses carry the totals on the final chunk, and the tracing lesson showed the same numbers as `llm.token_count.prompt` and `.completion` on each `LLM` span. If a provider doesn't report usage, estimate with a tokenizer and treat the numbers as approximate.

### Watching a conversation grow

The lab sends five questions in one growing conversation and records the input tokens each time:

```python
model = nexus_lab.model(lambda m: "a short answer")
history, used = [], []
for i in range(5):
    history.append(("user", f"question number {i} with a few more words"))
    reply = model.invoke(history)
    history.append(reply)
    used.append(reply.usage_metadata["input_tokens"])
print(used)           # [10, 23, 36, 49, 62]
```

The input grows by **13 tokens every turn**: each call resends the whole history, so call *k* pays for everything before it. (The scripted model counts words, so these are small numbers; the shape is what matters.) The output stays at 3 tokens each time. Total input across the five calls: 10 + 23 + 36 + 49 + 62 = **180**, even though the user typed only about 50 tokens' worth of new text. Real chats behave the same, as the messages lesson showed: ten turns of 400 tokens each resend 400 × (1 + 2 + … + 10) = **22,000** input tokens in total, against 4,000 if nothing were resent. A trace of your application will show this staircase directly, and it's the single most common reason that a chat feature's bill is larger than expected.

### What contributes to input tokens

| Component | Typical size | Often forgotten |
|---|---|---|
| **System prompt** | 200 to 3,000 tokens | Repeated on **every** call |
| **Tool definitions** | 100 to 400 tokens per tool | 20 tools can be 4,000+ tokens, every call |
| **Conversation history** | Grows each turn | Quadratic total (above) |
| **Retrieved passages** | k × chunk size (e.g. 4 × 250 = 1,000) | More chunks, more cost and more distraction |
| **Tool results** | Can be thousands | Stay in history for all later calls |
| **The user's message** | Small | Rarely the main cost |

When reading a trace, add these up for one `LLM` span; the surprise is usually that the user's own words are 2% of the input.

### Aggregating: per call, per request, per user

A single call's count is a number; patterns appear when you aggregate:

| Aggregate by | Question answered |
|---|---|
| **Model** | Which model drives spend? |
| **Step or feature** (the span name) | Is it the router, the retriever's rewriter or the final answer? |
| **User or tenant** | Who are the heavy users; is one account abusing the service? |
| **Release or prompt version** | Did last week's change raise costs? |
| **Time** | Daily spend; spikes |

This is exactly why traces carry `user.id`, release tags and span names (the Langfuse lesson): without those labels you can add up totals but not explain them.

### Reasoning and cached tokens

Two details of modern models affect counts:

- **Reasoning (thinking) tokens**: models that think before answering generate hidden tokens that are billed as output though you don't see them; a short visible answer can hide a long bill. Check `usage_metadata`'s output details and set effort or budget controls
- **Cached input tokens**: when a provider caches a repeated prefix (a long system prompt), those tokens are billed at a fraction of the normal rate; usage details report how many were cached. Keeping the stable parts of the prompt first and the volatile parts last makes caching work

### Reading the diagram

One box: `calls`. **Every model call in the application is a box like this one, each with its own input and output counts; the whole lesson is about collecting them, pricing them and acting on what the totals show.** Say how the input tokens in the five-turn lab grew, and what component of a request is usually largest.

### What an interviewer will push on

*"How do you track token usage in a LangChain application?"* "Every AI message has `usage_metadata` with input, output and total tokens, and tracing records the same on each LLM span; I aggregate by model, step, user and release, remembering that history, system prompt, tool definitions and retrieved text dominate input, and that reasoning tokens are billed as output."

*"Why does a long chat get more expensive per message?"* "Each call resends the whole history, so input tokens grow every turn and the total grows roughly quadratically; I trim or summarise history, cache stable prefixes and keep tool outputs short."

> **New words**
> - **Token:** a piece of text billed and processed by the model.
> - **Input / output tokens:** sent to / generated by the model.
> - **`usage_metadata`:** the per-reply token counts.
> - **Reasoning tokens:** hidden thinking tokens billed as output.
> - **Cached tokens:** a repeated prefix billed at a lower rate.
> - **Staircase growth:** input rising each turn as history accumulates.
> - **Aggregate:** sum or average grouped by a label.
> - **Prefix caching:** reusing a stable beginning of a prompt.

### Check yourself

**1. In the lab, by how many tokens did the input grow each turn?**
13, because each call resent the whole history.

**2. Which parts of a request are repeated on every call?**
The system prompt and tool definitions, plus the whole history.

## 2
### Price: per million

The caption: *"Keep prices in one table and date it: they change."* The picture adds `usage` and `price`: `calls → usage → price`.

### From tokens to rupees

Providers publish prices **per million tokens** (written "per 1M"), separately for input and output. The conversion is simple arithmetic:

> cost = (input tokens × input price + output tokens × output price) ÷ 1,000,000

Take illustrative prices (invented for teaching; real prices differ by provider and change often): a *small* model at **₹80 per million input** and **₹400 per million output** tokens, and a *big* model at **₹800 per million input** and **₹2,400 per million output**.

| Call | Input | Output | Cost |
|---|---|---|---|
| Small model, a typical chat turn | 2,000 | 300 | (2,000 × 80 + 300 × 400) ÷ 1,000,000 = (160,000 + 120,000) ÷ 1,000,000 = **₹0.28** |
| Big model, the same turn | 2,000 | 300 | (2,000 × 800 + 300 × 2,400) ÷ 1,000,000 = (1,600,000 + 720,000) ÷ 1,000,000 = **₹2.32** |

One turn: 28 paise versus ₹2.32. Multiply by traffic: 50,000 turns a day is ₹14,000 per day for the small model against ₹1,16,000 for the big one, an 8× gap that decides whether a feature is viable. (Always recompute with current prices.)

### One table, with a date

Prices change, models are retired, and different models have different structures (cached input, long-context surcharges, batch discounts). Scatter them through the code and a price change means a hunt through files. Keep them in **one table**, in one place, with the date you checked:

```python
PRICES_AS_OF = "2026-12-01"                      # check the provider's pricing page; update this date when you do
PRICES = {                                       # (input, output) in INR per million tokens
    "small": (80, 400),
    "big":   (800, 2400),
}

def cost_inr(model, input_tokens, output_tokens):
    i, o = PRICES[model]
    return (input_tokens * i + output_tokens * o) / 1_000_000
```

and attach the model name to each logged call, because a model's *name* is what you look up later. Historical records should carry the **price in effect at the time** (or the computed cost), or last year's totals will silently change when you update the table.

### The lab's report function

The lab asks for a report over a list of calls: each call a dictionary with `model`, `input`, `output` and `ms` (latency in milliseconds); `prices[model]` is `(input, output)` per million. It must return the total cost, the 50th and 95th percentile latencies, and the model that cost the most:

```python
import numpy as np

def report(calls, prices):
    by_model = {}
    for c in calls:
        i, o = prices[c["model"]]
        by_model[c["model"]] = by_model.get(c["model"], 0) + (c["input"] * i + c["output"] * o) / 1e6
    ms = [c["ms"] for c in calls]
    return {"cost": sum(by_model.values()),
            "p50": float(np.percentile(ms, 50)),
            "p95": float(np.percentile(ms, 95)),
            "top": max(by_model, key=by_model.get)}
```

Run it on the lab's data: three calls with prices `small = (1, 2)` and `big = (10, 30)`.

| Call | Model | Input | Output | Arithmetic | Cost | ms |
|---|---|---|---|---|---|---|
| 1 | small | 1,000,000 | 0 | 1,000,000 × 1 ÷ 1e6 | **1.0** | 100 |
| 2 | big | 100,000 | 100,000 | (100,000 × 10 + 100,000 × 30) ÷ 1e6 = 1 + 3 | **4.0** | 300 |
| 3 | small | 0 | 1,000,000 | 1,000,000 × 2 ÷ 1e6 | **2.0** | 200 |

By model: `small` = 1.0 + 2.0 = **3.0**, `big` = **4.0**. Total **7.0**. The top spender is `big`, **even though it made only one call and used the fewest tokens**: price per token dominates. That's the first lesson of costing: *count tokens × price, don't count calls.* Latencies [100, 300, 200] give p50 = **200** and p95 = **290** (the next section explains why).

Notice the design: costs are accumulated **per model** in a dictionary (`by_model.get(model, 0) + ...`), so the same pass gives both the grand total (`sum(by_model.values())`) and the biggest contributor (`max(by_model, key=by_model.get)`). The same shape works for per-user, per-step or per-release breakdowns: change the grouping key.

### Common pricing wrinkles

| Wrinkle | Effect |
|---|---|
| **Output costs several times input** | Verbose answers are expensive; ask for concise outputs |
| **Cached input discount** | Cached prefix tokens cost a fraction; structure prompts to benefit |
| **Batch discount** | Offline jobs submitted in bulk are cheaper but slower |
| **Long-context surcharge** | Very long prompts may cost more per token |
| **Reasoning tokens** | Billed as output, invisible in the reply |
| **Tool / search / image extras** | Hosted tools and images can be priced separately |
| **Currency and tax** | Providers bill in dollars; convert and add GST where applicable |
| **Minimums and rounding** | Small calls may round up; check |

For estimates, the simple formula is right to within these effects; for finance, reconcile with the provider's invoice.

### Where cost data comes from

| Source | Pros | Cons |
|---|---|---|
| `usage_metadata` in your own logs and traces | Per call, with your labels (user, step, release) | You maintain the price table |
| The provider's usage dashboard or API | The numbers you're actually billed | Rarely broken down by your labels |
| Langfuse (or similar) | Computes cost from model and tokens, groups by trace, user, session | Needs model price definitions kept current |

A healthy practice is to **reconcile monthly**: your own computed total against the invoice; a gap above a few percent means missing calls, wrong prices or untracked usage (background jobs, retries, evals).

### Budgets and guardrails

Costs are a risk like any other: put limits in code (the agent middleware lesson):

- A **per-request cap** on model calls and tokens, so a loop can't run forever
- A **per-user daily budget**, with a polite message when exceeded
- **Alerts** on daily spend versus the usual (a sudden 3× jump is a bug or abuse)
- **Kill switches** for expensive features
- **Eval and test runs** counted too: a nightly eval over 500 cases with a big model is a real expense

### Reading the diagram

Three boxes: `calls`, `usage` and `price`. **Calls produce usage counts; the price table converts them into rupees; and keeping that table in one dated place is what makes the conversion trustworthy and easy to update.** Say why `big` was the top cost in the lab despite making one call, and what a historical record should store.

### What an interviewer will push on

*"How do you estimate the cost of an LLM feature?"* "Take typical input and output tokens per call from traces, multiply by the model's per-million prices, then by calls per request and requests per day, including repeated history, tool definitions and retries, and compare against the revenue or value; I keep prices in one dated table and reconcile against the provider invoice."

*"Why can a model that is called rarely still be your biggest cost?"* "Cost is tokens times price per token, and a premium model can cost ten times more per token, so a single call to it can outweigh many small-model calls; I aggregate cost per model and per step to see where the money really goes."

> **New words**
> - **Price per million (per 1M):** the standard way tokens are priced.
> - **Price table:** one dated place for all rates.
> - **Reconcile:** compare your computed total with the invoice.
> - **Batch discount:** a lower price for slower, bulk jobs.
> - **Long-context surcharge:** higher rates for very long prompts.
> - **Budget / cap:** a limit on spend or usage.
> - **Kill switch:** a way to turn a feature off quickly.
> - **Group-by:** accumulating costs per model, user or step.

### Check yourself

**1. Compute the small-model turn: 2,000 input and 300 output at ₹80 and ₹400 per million.**
(2,000 × 80 + 300 × 400) ÷ 1,000,000 = ₹0.28.

**2. Why store the price in effect at the time with each record?**
Otherwise updating the price table silently changes old totals.

## 3
### Act: the biggest first

The caption: *"Find which step spends the most before optimising."* The picture's last box: `dashboard`.

### Percentiles: why the average lies

Cost is about tokens; **latency** is about waiting, and for waiting the right statistics are **percentiles**. The p50 (median) is the value half the requests are under; the **p95** is the value 95% of requests are under, so 1 in 20 is slower. Take ten response times in milliseconds:

```
900, 950, 1000, 1050, 1100, 1200, 1300, 1400, 1500, 9000
```

| Statistic | Value | What it says |
|---|---|---|
| Mean (average) | **1,940 ms** | Dragged up by one slow call; no real user experienced "1.9 s" |
| **p50** | **1,150 ms** | The typical experience |
| **p90** | **2,250 ms** | Nine in ten are faster |
| **p95** | **5,625 ms** | The tail is already painful |
| Max | 9,000 ms | The worst case |

The mean (1.9 s) tells you neither the typical experience (1.15 s) nor the bad one (5 s or more). **Report p50 and p95 (and p99 for important paths), never only the average.** In the lab's report, three latencies [100, 300, 200] give p50 = 200 and p95 = 290: NumPy's `percentile` interpolates between sorted values (95% of the way between 200 and 300 gives 290).

A second, larger example shows why the tail matters at scale: a service where 95 of 100 calls take 1 s and 5 take 12 s has a mean of 1.55 s, a median of 1 s, a p95 of about 1.55 s (just at the edge of the slow group) and a **p99 of 12 s**. A user who makes ten calls in a session will almost certainly meet at least one 12-second call: `1 − 0.95^10 ≈ 40%` of sessions. Tail latency is *user experience*, not a statistic.

For agents, latency adds up across steps: five sequential model calls of 2 s each is 10 s before any tool time. The trace waterfall shows which step to attack, and whether steps could run in parallel.

### The decision rule: measure first, then pull the biggest lever

With cost and latency data per step, the biggest rule of optimisation applies: **find where the spend actually is before changing anything.** An optimisation on a step that is 3% of the bill is a waste of an afternoon.

A worked example (illustrative numbers). A support assistant costs ₹1.60 per conversation turn on average. A trace breakdown shows:

| Step | Model | Avg input tokens | Avg output | Cost per turn | Share |
|---|---|---|---|---|---|
| Query rewriter | small | 800 | 40 | ₹0.08 | 5% |
| Retrieval + rerank | (no LLM) | | | ₹0.02 | 1% |
| Router / classifier | small | 700 | 10 | ₹0.06 | 4% |
| **Answer writer** | big | 3,200 | 350 | **₹1.30** | **81%** |
| Safety check | small | 500 | 5 | ₹0.04 | 3% |
| Titles and summaries | small | 600 | 60 | ₹0.10 | 6% |
| **Total** | | | | **₹1.60** | 100% |

The answer writer is four-fifths of the spend. Rewriting the router's prompt to save 20% of 4% is a 0.8% saving; improving the answer writer by 20% is a 16% saving. **Biggest first.**

### The levers, in the order they usually pay

| Lever | What it does | Typical effect | Risk |
|---|---|---|---|
| **Remove the unnecessary call** | Skip a step with a rule, cache or condition | 100% of that step | None if the step was truly redundant |
| **Shorten the input** | Trim history, fewer or smaller retrieved chunks, shorter system prompt, fewer tools in the list | Proportional to tokens removed | Dropping something the model needed |
| **Cache** | Cache a stable prompt prefix (provider feature); cache identical requests' results | Large on repeated prefixes or repeated questions | Stale answers; cache keys must include everything relevant, including the user's permissions |
| **Shorten the output** | Ask for concise answers, limit `max_tokens`, structured output instead of prose | Output tokens cost most | Truncated or terse answers |
| **Use a smaller model for easy steps** | Route classification, extraction and formatting to a cheap model | 5 to 10× on that step | Quality drop; **measure with an eval first** |
| **Reduce reasoning effort** | Lower the thinking budget when tasks are easy | Fewer hidden tokens, faster | Worse on hard tasks |
| **Batch offline work** | Use batch APIs for non-urgent jobs | Often about half price | Latency of hours |
| **Parallelise independent steps** | Run independent calls concurrently (asyncio lesson) | Latency drops; cost unchanged | Rate limits |
| **Stream** | Show tokens as produced | Perceived latency, not cost | None |
| **Retry and timeout hygiene** | Fewer blind retries; cap loops | Removes waste from failures | Missing real recoveries |

Latency levers overlap: fewer calls, shorter prompts, smaller outputs and smaller models all speed things up as well. **Time to first token** is improved by shortening input and caching; **total time** by shortening output and parallelising.

### Quality is the other axis

Every lever above can **hurt quality**. Cheaper is only better if the answers stay good enough, which is why this lesson's next neighbour is **evals**: before you swap the big model for a small one in the writer step, run your test set through both, compare scores, cost and p95, and decide with numbers. The standard pairing:

| Change | Check |
|---|---|
| Smaller model | Eval score, refusal and format failures |
| Trimmed history | Questions that depend on earlier turns |
| Fewer retrieved chunks | Recall of the right chunk (retrieval lesson) |
| Shorter answers | User satisfaction, completeness rubric |
| Cache | Staleness and permission leaks |

### Dashboards and alerts

A cost-and-latency dashboard (the picture's last box) usually shows, per day or hour: **total spend** and spend by model, step and release; **p50 and p95 latency** by step; **tokens in and out**; **error and retry rates**; **cache hit rate**. Add **alerts**: daily spend above 1.5× the usual, p95 above your target for 10 minutes, error rate above 2%. And review it: a weekly ten-minute look at the biggest step and the biggest user catches creep before it's expensive.

### Putting numbers on a decision

Before building any optimisation, estimate: **saving per day = (tokens or cost saved per request) × (requests per day)** against **engineering time and quality risk**. In our example, moving the *titles and summaries* step (₹0.10 per turn) to cache-friendly short prompts saves maybe ₹0.03 per turn; at 20,000 turns a day that's ₹600 per day, about ₹18,000 a month. Switching the answer writer to a mid-size model might save ₹0.60 per turn, ₹12,000 per day, if the eval says quality holds. The second matters far more, but also needs the eval. Rank by *saving × confidence ÷ effort*.

### The whole answer, in one minute

> "Every model reply carries `usage_metadata` with input and output tokens, which traces also record per LLM span; I convert them to rupees with one dated table of per-million prices, accumulate per model, step, user and release, and reconcile monthly with the invoice. Input is dominated by repeated system prompt, tool definitions, history and retrieved text, so chats grow roughly quadratically, and output and reasoning tokens cost more per token. For latency I report p50 and p95, and p99 for critical paths, never just the mean, because the tail is what users feel and agents add the latency of sequential steps. Before optimising I find which step spends the most, then pull levers in order: remove unnecessary calls, shorten inputs, cache, shorten outputs, route easy steps to smaller models, lower reasoning effort, batch offline work and parallelise independent steps, checking every change against an eval set so quality doesn't silently fall, with budgets, dashboards and alerts to catch regressions."

### Reading the diagram

Four boxes: `calls`, `usage`, `price` and `dashboard`. **The dashboard is the end of the line and the start of the work: it shows which step spends the most and which request is slowest, and that tells you which lever to pull first.** Say what the mean of ten response times hid in our example, and which step you would optimise first in the support-assistant table.

### What an interviewer will push on

*"How would you reduce the cost of an LLM application?"* "Measure first: break down cost and latency by step, model and user from traces; then target the biggest step with the cheapest safe lever, removing redundant calls, shortening history and retrieved text, caching stable prefixes and repeated answers, limiting output length, routing easy steps to smaller models, and batching offline work, validating each change against an eval set for quality."

*"Why use p95 rather than the average for latency?"* "The average is distorted by a few slow calls and describes nobody's real experience, whereas p50 shows the typical case and p95 or p99 show the tail users actually notice, which compounds across multi-step agents and repeated calls in a session."

> **New words**
> - **Percentile (p50, p95, p99):** the value below which that percent of cases fall.
> - **Tail latency:** the slowest few percent of responses.
> - **Time to first token:** wait until output starts.
> - **Lever:** a change that reduces cost or latency.
> - **Cache hit rate:** the share of requests served from cache.
> - **Regression:** a change that makes something worse.
> - **Budget alert:** a notification when spend crosses a threshold.
> - **Saving × confidence ÷ effort:** a simple way to rank optimisations.

### Check yourself

**1. For the ten response times above, what is the p50 and why does it differ from the mean?**
p50 is 1,150 ms; the mean (1,940 ms) is pulled up by the single 9,000 ms call.

**2. In the support table, why optimise the answer writer first?**
It accounts for about 81% of the cost, so any improvement there outweighs changes to smaller steps.
