## Decisions and trade-offs

- **Block, challenge or review:** graded responses reduce harm from mistakes.
- **Rules alongside a model** for new attacks and explainability.
- **Latency budget** inside the payment.

## How it fails

Attackers adapt within days. Labels arrive weeks later through disputes, and blocked transactions are never labelled. A stale feature makes a burst look normal. A threshold change blocks good customers in bulk.

## In production

Fail to a rules-only mode if the model is unavailable, keep a small controlled sample to measure false positives, record reasons for each decision, give customers an appeal and monitor approval rates by segment for unfairness.
