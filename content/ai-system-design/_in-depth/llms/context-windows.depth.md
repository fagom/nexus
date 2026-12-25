## Decisions and trade-offs

- **Stuff, retrieve or summarise:** long context is simple and costly per call; retrieval is cheaper and can miss.
- **Order:** put instructions clearly and keep stable content first to benefit from prefix caching.
- **What to drop** when full.

## How it fails

Information in the middle of a very long prompt is used less reliably. History pushes the instructions out. Latency and cost grow each turn. Irrelevant material distracts the model and lowers accuracy.

## In production

Count tokens before sending and reserve room for the reply. Trim deliberately and log when you do. Monitor prompt size per request, since it creeps upwards as features are added, and it is often the main cost.
