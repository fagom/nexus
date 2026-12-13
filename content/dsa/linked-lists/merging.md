## Patterns

- **Merge:** dummy head, take the smaller, attach the remainder.
- **Add two numbers:** walk both lists with a carry until both are empty *and* the carry is zero.
- **Reorder (first, last, second, …):** find the middle, reverse the second half, then weave the two halves. It composes the three list skills.

## Where this appears in systems

Merging sorted runs is the heart of LSM-tree compaction, external sorting and merging search results from shards.
