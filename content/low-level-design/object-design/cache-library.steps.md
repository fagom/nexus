## 1
`get_or_load(key, loader)` returns the cached value or computes it once. Say whether a missing key returns nothing or raises, whether capacity counts entries or bytes, and whether each entry may have its own expiry.

## 2
A hash map from key to node plus a doubly linked list ordered by last use. A `get` moves the node to the front; when full, the tail is removed from both. Each step is O(1).

## 3
An `EvictionPolicy` with `on_access`, `on_add` and `victim` lets the cache stay unaware of LRU or LFU. LFU needs a map from frequency to a list, plus the current minimum, to stay constant time.

## 4
An expired entry found by `get` is removed and treated as missing. Keys never read again would stay, so a background task samples and deletes expired ones. Inject a clock to test expiry without sleeping.

## 5
Keep a map of key to in-flight future. The first caller creates it and loads; others wait on it. Remove it afterwards, also on failure, or one error is served for ever.

## 6
One lock around map and list is easy to get right. Even `get` writes, by reordering, so a read-write lock does not help. Sixteen shards, each a small cache with its own lock, scale far better.

## 7
A hit rate of 40% may mean the cache is too small or the data is not reused. Count loads and their failures separately. Without these numbers you cannot choose a capacity.
