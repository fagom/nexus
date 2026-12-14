## 1
A billion vectors of 1,024 numbers at 4 bytes each is 4 TB, before any index structure. So the design is about what stays in memory and what goes to disk.

## 2
Compressed codes of 64 bytes need 64 GB. The top few hundred are then rescored using full vectors from disk. Memory cost then drops by a factor of more than fifty.

## 3
Each query walks from coarse links to fine ones, comparing a few thousand vectors instead of a billion. More hops improve recall and add latency. That trade is tuned per collection against measured recall.

## 4
Updating a large graph in place is slow, so queries search both the new small index and the big ones, merging results. Deletes are marked and cleaned up when segments are rebuilt.

## 5
If one user owns 0.01% of vectors, the nearest 100 overall may contain none of theirs. Partitioning avoids that. Always test with your smallest tenants.

## 6
Embeddings from different models are not comparable, so the whole collection is embedded again before switching. Keep the old index until the new one has proved itself. Budget for double storage during the switch.

## 7
Nothing errors when results are merely worse. Compare against exact search on a sample and alert on a fall. Break it down by tenant and filter, where problems hide. Run the check after every index rebuild too.
