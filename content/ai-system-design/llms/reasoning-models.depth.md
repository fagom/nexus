## Decisions and trade-offs

- **Thinking budget:** more helps hard problems and adds latency and cost to easy ones.
- **Route by difficulty:** a fast model by default, a reasoning model when needed.
- **Verify or trust:** where an answer can be checked, check it and retry.

## How it fails

Long reasoning that arrives at a wrong premise confidently. Shown reasoning that does not reflect what drove the answer. Output limits consumed by thinking, leaving no answer. Timeouts set for ordinary models.

## In production

Stream or run asynchronously, raise timeouts deliberately and cap tokens. Track cost per solved task, since a dearer call that succeeds once can be cheaper than three cheap failures. Do not treat the reasoning text as an audit record.
