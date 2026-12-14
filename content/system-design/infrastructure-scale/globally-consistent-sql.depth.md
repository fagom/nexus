## Decisions and trade-offs

- **Strong consistency costs round trips:** writes wait for a quorum, possibly across regions.
- **Data placement:** keep a user's rows together and near them.
- **Stale reads on request** are much cheaper where acceptable.

## How it fails

Transactions that span many shards are slow and abort under contention. Sequential primary keys send all inserts to one range. Loss of a majority in a group stops its writes. Schema and query habits from a single-node database produce surprising latency.
