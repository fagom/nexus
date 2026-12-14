## 1
For “red” the index lists documents 3, 9 and 12, with positions and counts. A two word query intersects two lists, far cheaper than reading documents. Words are lowercased and reduced to stems first, so “running” also finds “run”.

## 2
Each shard holds a slice of documents with a complete index for them, so adding documents touches one shard. Replicas add query capacity and survive failures. Splitting by word instead would make some shards far busier and every multi-word query cross machines.

## 3
The broker asks every shard for its best ten and merges them. Cost grows with the number of shards, which is why shards are not made needlessly small.

## 4
A fast formula such as BM25 narrows millions to hundreds; a slower model using more signals orders those. Spending the expensive step on every match would be unaffordable.

## 5
Query popularity is very skewed, so a result cache answers a large share with one lookup. It must expire when the index updates. A small share of queries is new every day, so the cache helps but cannot replace a fast index.

## 6
Set a deadline per shard and merge what arrived, noting that the result is partial. For most web search, losing 1% of documents is unnoticeable. Count how often results are partial, so a sick shard is noticed and replaced.

## 7
If each shard is slow 1% of the time, a query to 100 shards meets a slow one about 63% of the time. Tail latency dominates at fan-out. Send a second copy of the request to a replica if the first is late, and use whichever answers.

## 8
Send a second request after the usual 95th percentile delay and take whichever returns first. It adds a few percent of load and cuts the tail sharply.
