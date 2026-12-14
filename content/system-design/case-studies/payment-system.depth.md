## Decisions and trade-offs

- **Correctness before availability:** when the outcome is unknown, record it as pending and resolve it, never guess.
- **Append-only ledger** over updating balances, so every figure can be explained.
- **Store card data or not:** use the provider's tokens and stay out of the strictest compliance scope.

## At large companies

Stripe's account of its API design describes clients sending an `Idempotency-Key` so that a request interrupted by a network failure can be retried without repeating the charge.
