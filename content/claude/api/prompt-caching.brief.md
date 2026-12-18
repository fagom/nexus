### What this is about
Prompt caching reuses the processed form of an identical prompt prefix. You price requests that write and read the cache, read the usage fields to see whether it works, and find the first block that breaks the prefix.

### What you need to know
- The prompt renders as tools, then system, then messages; a hit needs an identical prefix.
- A write costs more than normal input (1.25 times for 5 minutes, 2 times for 1 hour); a read costs a small fraction, which depends on the model.
- Usage fields: `cache_creation_input_tokens`, `cache_read_input_tokens` and `input_tokens` (after the last breakpoint).
- Reads that stay at zero mean the prefix changes, is below the minimum length, or expired.

### What you'll do
Run the cell to see two usage records. Then do the tasks: price a request, build a cache report, and find the first diverging block.

## Task 1
Write `usage_cost(usage, in_price, out_price, write_mult=1.25, read_mult=0.1)`.

## Task 2
Write `cache_report(usages)` returning the statuses and the hit rate.

## Task 3
Write `first_divergence(prev, new)` returning the index of the first block that differs, or `None`.
