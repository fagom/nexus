## 1
First try the cheaper steps: better indexes, a larger machine, caching and archiving old rows.

## 2
Joins and transactions that cross shards become the application's problem, which is the main cost.

## 3
Pick the key that appears in most queries and spreads load; changing it later means moving everything.

## 4
Plain `mod N` moves most rows when N changes, so prefer a ring or fixed logical partitions.

## 5
Measure traffic per key, since averages hide it.

## 6
Move a partition by copying it, catching up on changes, then switching the route.
