## Decisions and trade-offs

- **Separate towers** allow precomputed item vectors and limit interactions between user and item.
- **Negative sampling** shapes what is learned.
- **Index refresh** cadence.

## In production

Ship the user tower and item index from the same model version, or results are meaningless. Monitor recall against exact search, include other candidate sources for new items and keep a popular-items fallback.
