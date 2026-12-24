## Decisions and trade-offs

- **Layers** allow concurrent experiments and risk interactions.
- **Sequential testing** permits early stopping honestly at some cost in power.
- **Self-service** against review.

## In production

Automate checks for sample ratio mismatch and guardrail breaches with automatic stop. Define metrics once, keep assignment consistent and log exposure at the moment the user actually sees the change.
