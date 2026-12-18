## Reasoning as a spend decision

Thinking converts tokens into quality on problems where deliberation helps. Treat it like any compute budget: allocate it where the marginal quality per dollar is highest and cut it where it is not. The key analytic fact is that returns diminish and differ by task. Multi-step reasoning, planning, debugging and long agent trajectories gain a lot; lookup, formatting, routing and short-form chat gain little. An adaptive system spends where the model judges it useful, and effort sets how freely it spends. Your job is to choose the ceiling per route using evidence, and to monitor that the evidence stays valid as models and traffic change.

## Parameter surface and compatibility

The surface differs by model: some always think, some can switch off, some use token budgets, some accept per-message effort, some offer fast mode. Encode the differences in one place, a capability table or a thin wrapper like the lab function, and test it so unsupported combinations fail in CI. Use the Models API to read capabilities at runtime where possible, and keep a fallback behaviour for unknown models. A model upgrade is a configuration change that deserves the same review as a code change, because parameter validity, defaults and calibration can all shift.

## Interaction with tools and caching

In agent loops, thinking blocks accompany tool calls and must be replayed intact. Edits to earlier blocks can fail a prefix check or invalidate caches. Changing effort at the top level mid-conversation invalidates cached messages, which per-message effort avoids on models that support it, so long sessions that vary effort should use that feature or accept cold requests at the change. Thinking tokens inflate outputs, which are the most expensive tokens, so route-level effort is usually the largest single cost knob after caching.

## Latency and UX

Reasoning adds time before the answer. With display omitted, users see nothing until text arrives; request summaries or progress updates to show activity, stream the response, and set expectations for slow routes. Offer cancellation. For background jobs, latency matters less and higher effort is often right. For interactive paths, measure the p95, not just the median, since the hardest requests dominate perceived slowness.

## Evaluation methodology

Compare effort levels on a fixed set with a stable grader. Control randomness by repeating runs and reporting variance, because a few points of difference on forty items can be noise. Include cost and latency in the same table. Use paired comparisons when possible (same inputs per level). Look for non-monotonic results, which happen, and for tasks where no level passes, a sign that the bottleneck is knowledge, tools or the prompt. Keep the eval set and results with the code so that regressions after a model change are visible.

## Decisions and trade-offs

Higher effort versus a larger model versus a better prompt versus more tools: each can fix a quality gap, with different costs, and measurement decides. Per-route settings versus a global default: more configuration versus less waste. Visible reasoning summaries versus omitted: better UX and debuggability versus a few more tokens and the temptation to treat summaries as faithful explanations, which they are not guaranteed to be. Fast mode versus standard: latency versus a price premium.

## How it fails

Reasoning setups fail through invalid parameter combinations (400s after a model change), truncation because thinking consumed `max_tokens`, hidden cost growth after a default changes, UX silence from omitted display, dropped or edited thinking blocks that break tool loops, global effort settings that overpay on easy routes or underperform on hard ones, and untested assumptions that a setting tuned for one model carries to the next.

## In production

Teams keep a model and effort configuration per route with the eval results that justify it, run the evals on every model or prompt change, alert on token usage per request, set `max_tokens` with headroom for reasoning, stream long-running routes, preserve assistant content intact in histories, and review the capability table when new models ship.

## Interview angles

- "How do you control how much a model reasons?" Adaptive thinking plus the effort setting in `output_config`; on older models, a thinking token budget.
- "Why might a request with `budget_tokens` fail?" Newer models reject it with a 400; use adaptive thinking and effort.
- "What happens to thinking tokens in billing?" They are billed as output tokens and count toward `max_tokens`.
- "How do you pick an effort level?" Run an eval across levels, record quality, cost and latency, and choose the cheapest level that meets the bar, per route.
- "What must you do with thinking blocks in a tool loop?" Return them unchanged with the assistant message; do not edit or drop them.
