## 1
A collector trades three things: how long it stops the application, how much CPU it uses and how much extra memory it needs. A nightly batch cares about total time; an API with a 99th percentile target cares about pauses. Write the target down, for example pauses under 100 ms.

## 2
G1 divides the heap into regions and aims at a pause goal, 200 ms by default. ZGC keeps pauses around a millisecond on very large heaps, using more CPU and headroom. Parallel gives the most throughput with long pauses. Serial suits small containers with one core.

## 3
Turn on `-Xlog:gc*:file=gc.log` in production; it is cheap. Look at pause lengths, how often they occur and how much memory stays in use after old collections. If that floor keeps rising you have a leak, and no collector setting will fix it.
