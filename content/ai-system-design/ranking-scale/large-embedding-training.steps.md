## 1
2 billion × 64 × 4 bytes is 512 GB, and optimiser state can double or triple it. No single GPU holds it. Sharding the tables is therefore unavoidable.

## 2
Each batch touches only a tiny fraction of rows, so fetch them by ID and update just those. The dense network is small and copied everywhere. This split is often called hybrid parallelism.

## 3
Popular users and items appear constantly. Caching or replicating their rows evens out the load on shards. Watch for shards that stay hot despite caching.

## 4
Random splits let the model see the future. Training up to Tuesday and testing on Wednesday matches how it is used. This also shows how quickly the model goes stale.

## 5
An ID seen twice learns nothing useful and wastes memory. New IDs can share a default until they earn a row. This keeps the table from growing without limit.

## 6
Shipping hundreds of gigabytes each time is impossible; changed rows are a small share. Send a full snapshot now and then to correct drift.

## 7
A logging bug or a bot attack can poison the model within minutes. Check metrics before publishing and keep yesterday's ready. Gate each publish on a few sanity metrics.
