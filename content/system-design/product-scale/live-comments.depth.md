## Decisions and trade-offs

- **Completeness against legibility:** nobody can read thousands of comments a second, so sample.
- **Batch** messages over a fraction of a second to cut overhead.
- **Moderate before or after display.**

## In production

Cap per-viewer rate and buffer, and drop to slow clients rather than queue. Rate-limit posting per user. Be able to remove a comment from every screen quickly and to slow or close a stream's comments. Watch delivery delay, dropped messages and connection counts per server, and pre-scale for known events.
