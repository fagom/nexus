## The rule

For the k **largest**, use a **min**-heap of size k; for the k smallest, a max-heap. The root is the one to evict.

## Alternatives

- **Quickselect:** O(n) average, in place, needs all data.
- **Bucket sort:** O(n) when the key range is bounded (frequencies).
- **Distributed top-k:** each shard returns its top k and a merger combines them. Exact for scores per item; only approximate when one item's count is spread across shards.
