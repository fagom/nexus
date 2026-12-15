## 1
Training computes “purchases in 30 days” in SQL over history; serving computes it in application code. A small difference in time zones or refunds changes results, with no error raised.

## 2
A prediction has a few milliseconds to fetch dozens of values, so they are precomputed and held in a key-value store by user or item. A missing value needs a defined default, and training must use the same one.

## 3
The offline store keeps what each value was at every moment, which is what allows training sets to be built correctly later. Without history you can only join today's values onto old events, which leaks the future.

## 4
Define the feature once and generate both the batch and streaming computation from it, so the two cannot drift apart. A shared definition also lets a second team reuse the feature instead of writing a slightly different one.

## 5
For a payment on 3 March, use the count as of that instant, not today's. Otherwise the model sees the chargeback that came after and looks falsely brilliant.
