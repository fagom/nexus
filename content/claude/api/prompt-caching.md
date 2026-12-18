## Marking a breakpoint

`cache_control: {"type": "ephemeral"}` on a content block (5 minute lifetime, the default) or `{"type": "ephemeral", "ttl": "1h"}`. At most 4 breakpoints per request. A top-level `cache_control` on the request places one automatically on the last cacheable block.

## Rules

The prefix renders in the order `tools`, `system`, `messages`. Put stable content first and anything that changes (timestamps, per-request ids, the user's question) after the last breakpoint. There is a minimum cacheable length that depends on the model, from 512 to 4096 tokens: shorter prefixes silently do not cache.

## Economics

A write costs 1.25 times normal input for the 5 minute lifetime and 2 times for 1 hour. A read costs a fraction of normal input, about a tenth on many models and less on some of the newest. A read refreshes the timer at no extra cost.

## Verifying

`usage.cache_creation_input_tokens` (written), `usage.cache_read_input_tokens` (read) and `usage.input_tokens` (uncached, after the last breakpoint).
