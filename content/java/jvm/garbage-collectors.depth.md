## Going deeper

G1 splits the heap into regions, collects those with the most garbage first and sizes its work to a pause target. Objects larger than half a region are allocated specially and can fragment the heap. ZGC marks and moves concurrently, using barriers in application code, which costs some throughput. Allocation rate drives collection frequency, so reducing needless allocation helps every collector.

## Harder questions, answered

**p99 latency spikes match GC pauses. What now?** Confirm in the log, check heap headroom and allocation rate, then consider the pause target or ZGC, changing one thing at a time under representative load.

**Is more heap always better?** It lowers frequency and raises footprint and cost, and above about 32 GB compressed references are lost, so each reference grows.
