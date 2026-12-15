## 1
When latency jumps at 14:05, list what happened around then: a release, a config flag, a traffic spike, a batch job, a slower database. Most incidents follow a change. Rolling back a recent deploy to restore service usually comes before understanding why it broke.

## 2
`jcmd <pid> Thread.print` shows where threads are stuck; take three, ten seconds apart. `jcmd <pid> GC.heap_dump` shows what holds memory, though it pauses the process and contains real data. Java Flight Recorder samples CPU, allocations and locks with low enough overhead for production.

## 3
State the hypothesis as a prediction: “if the pool is too small, raising it will cut waiting time without raising database latency”. Change one thing and compare the same percentile under similar load. If it did not move, undo it, or the system collects unexplained settings.
