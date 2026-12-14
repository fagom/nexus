## Going deeper

Count the right failures: timeouts and server errors should open a breaker, a 404 should not. Base the decision on a rate over a sliding window with a minimum volume, per dependency and ideally per operation. In half-open let only a few probes through. Each instance holds its own breaker state, so behaviour differs across a fleet.

## Harder questions, answered

**Breaker, retry or timeout first?** The timeout bounds one attempt, retries wrap it and the breaker observes the outcome and stops both when the dependency is clearly down.

**What fallback for payments?** Usually none that pretends success: accept and queue if the business allows, otherwise fail clearly.
