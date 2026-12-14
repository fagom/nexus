## 1
A search over 100 shards returns only when the last one answers. The average shard time says little about how long the user waits. If a shard takes 10 ms usually and 500 ms once in a hundred, this query is slow more often than not.

## 2
This follows from 1 − 0.99¹⁰⁰. A rare hiccup on one machine becomes the normal experience of the whole request.

## 3
Use it only for reads or idempotent work, and cap the extra requests, or a general slowdown doubles the load when the system can least take it.

## 4
Search results missing one shard of a hundred are usually fine. A bank balance is not; say which results may be partial. A 200 ms budget might give shards 150 ms and keep the rest for merging.

## 5
At 90% utilisation a request waits far longer than at 60%. Separate background work from serving, and measure percentiles rather than averages. Request hedging hides some of it, but cannot help when every machine is near saturation.
