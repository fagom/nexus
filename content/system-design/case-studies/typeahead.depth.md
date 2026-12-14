## Decisions and trade-offs

- **Precompute or compute:** storing the top results per prefix answers in microseconds and lags new trends.
- **Client behaviour:** wait a short moment between keystrokes and cancel superseded requests.
- **Personalisation** improves relevance and defeats shared caching.

## In production

Filter offensive and private suggestions before they are indexed, and be able to remove one within minutes. Do not surface a query typed by very few people, which could expose someone. Build the index offline, validate it, swap it atomically and keep the previous one. Watch latency at the client, since the budget is what a typist notices, and the share of keystrokes with no suggestion.
