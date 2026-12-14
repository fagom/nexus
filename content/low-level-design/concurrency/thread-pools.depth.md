## Decisions and trade-offs

- **One pool or one per dependency.**
- **Queue or reject** when busy.
- **Fixed or elastic size.**

## In production

Measure queue wait, not only execution time. Give tasks deadlines, propagate cancellation and request context, surface exceptions and shut down in order: stop intake, drain, then interrupt.
