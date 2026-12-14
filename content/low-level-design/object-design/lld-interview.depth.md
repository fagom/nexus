## Decisions and trade-offs

- **How much to build:** agree the use cases first and design for those, naming where extension would go.
- **Classes or functions:** use a class where there is state or a rule to protect.
- **Working code or diagrams:** a small runnable core shows more than many boxes.

## How it fails

Patterns applied before requirements exist, one class that does everything, public mutable state, and no thought about two users acting at once.

## In production

Real designs also need persistence, errors callers can act on, logging and tests. Say how each would attach: an interface for storage, a clock passed in, exceptions with meaning. Ask what changes most often and isolate that.
