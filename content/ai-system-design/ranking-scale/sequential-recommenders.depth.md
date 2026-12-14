## Decisions and trade-offs

- **History length** against latency.
- **Update on each event or periodically.**
- **Session intent against long-term taste.**

## In production

The event sequence used online must match training in order and filtering. Handle missing or delayed events, cap sequence length, and delete history on request.
