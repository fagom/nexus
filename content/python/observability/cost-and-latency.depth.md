## Where cost comes from

Model cost is input tokens and output tokens, each at its own price, sometimes with a discount for cached input. An agent that loops eight times sends the growing history eight times, so cost rises much faster than the number of steps.

## Latency

Separate time to first token, which users feel, from total time. Sequential calls add up; independent ones can run in parallel. Report percentiles: a mean hides the slow one in a hundred.

## Levers

Shorter prompts and tool results, smaller models for easy tasks, prompt caching for stable prefixes, caching whole answers where appropriate, limiting output length, and removing calls that change nothing.

## Worked example: a cost report

```python
def report(spans, prices):
    """prices: model -> (per million input, per million output)"""
    calls = [s for s in spans if "model" in s["attrs"]]
    if not calls:
        return {"calls": 0, "cost": 0.0, "p95_ms": 0.0, "unpriced": []}
    cost, unpriced = 0.0, set()
    for s in calls:
        a = s["attrs"]
        if a["model"] not in prices:
            unpriced.add(a["model"])
            continue
        inp, out = prices[a["model"]]
        cost += (a.get("input_tokens", 0) * inp + a.get("output_tokens", 0) * out) / 1_000_000
    times = sorted(s["ms"] for s in calls)
    p95 = times[max(0, -(-95 * len(times) // 100) - 1)]
    return {"calls": len(calls), "cost": cost, "p95_ms": p95, "unpriced": sorted(unpriced)}
```

Unknown models are reported instead of silently costing nothing, which is how budgets are missed after a model change. The percentile uses the nearest rank. Prices are passed in because they change.

## Decisions and trade-offs

- **Quality, cost, speed:** state the target for each and measure all three together.
- **Caching answers** saves much and can serve stale or wrong-user content if the key is incomplete.
- **Cheaper model with a fallback** adds complexity and a second path to test.

## How it fails

- A loop or abusive user running up a bill overnight.
- Optimising average cost while a few requests are a hundred times dearer.
- Retries doubling spend invisibly.

## In production

Set limits per request, per user and per day, with alerts before the limit. Track cost per successful task, not per call. Watch the distribution and read the most expensive traces each week; they usually reveal a fixable bug.

## Debugging it

When spend jumps, break it down before optimising: by feature, model, user and request type, and into input, cached input and output tokens. The cause is usually one thing, such as a history that is no longer trimmed, a retry storm, a loop without a cap, or one heavy user. For latency, compare percentiles rather than averages and look at a slow trace: sequential calls that could run together and repeated lookups are common.

## Testing it

Count tokens in tests for representative requests and fail if the prompt grows beyond a budget; prompt bloat arrives one helpful sentence at a time. Test that the spend cap actually stops a runaway loop, and that the fallback model is exercised when the main one is unavailable.

## Trading off the levers

A smaller model is cheaper and faster and may fail more; a failed task that is retried on the large model costs more than starting there. Caching saves money when requests or prefixes repeat and risks serving stale or another user's content if the key is wrong. Streaming improves perceived latency without reducing cost. Batch interfaces are cheaper for work that can wait. Measure each against quality on your own evaluation set, and report cost per successful task, not per call.

## Interview follow-ups

**Which percentile do you care about?** The tail that users feel, often the 95th or 99th, and time to first token separately for chat.

**How would you set a per-user limit?** Count tokens before and after the call, enforce atomically, return a clear message, and alert well before the organisation's budget is reached.

**Where is the cheapest token?** The one not sent: shorter system prompts, fewer and better passages, trimmed tool output.

## Under load

Provider limits are counted in requests and tokens per minute, so capacity is a token calculation: peak requests times tokens each, with headroom. Retries after rate limiting add load exactly when there is none to spare, so back off and shed low-priority work first. Keep a queue for batch jobs that can yield to interactive traffic. Latency has parts, queueing, time to first token and generation, and each has a different remedy, so record them separately before deciding what to change.

## Guarding the budget

Alert on the rate of spend, not only the monthly total: a loop can burn a month's budget overnight. Have a switch that disables an expensive feature without a deployment.

## Check yourself

Estimate the monthly cost of a chat feature from users per day, turns per user and tokens per turn, including the history resent each turn. Then halve it on paper and say what each saving might do to quality.
