## Real costs and memory

Merging reads each input once and needs only the current heads, so it works on data far larger than memory. Merging many inputs uses a heap for `O(n log k)`.

## Where it is used

External sorting, combining sorted log files and compaction of sorted tables in log-structured stores.
