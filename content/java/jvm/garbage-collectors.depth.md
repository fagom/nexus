## Going deeper

G1 splits the heap into regions, collects those with the most garbage first and sizes its work to a pause target. Objects larger than half a region are allocated specially and can fragment the heap. ZGC marks and moves concurrently, using barriers in application code, which costs some throughput. Allocation rate drives collection frequency, so reducing needless allocation helps every collector.

## Harder questions, answered

**p99 latency spikes match GC pauses. What now?** Confirm in the log, check heap headroom and allocation rate, then consider the pause target or ZGC, changing one thing at a time under representative load.

**Is more heap always better?** It lowers frequency and raises footprint and cost, and above about 32 GB compressed references are lost, so each reference grows.

## A worked example

A service allocates 500 MB per second with a 1 GB young generation. It fills every two seconds. If each young collection takes 20 ms, the application is paused for 10 ms of every second, about 1%. Halving allocation halves the number of pauses; a larger young generation also makes them rarer, and their length depends mainly on survivors, not on size.

```
java -XX:+UseG1GC -XX:MaxGCPauseMillis=100 \
     -Xms4g -Xmx4g -Xlog:gc*:file=gc.log:time -jar app.jar
```

Setting the initial and maximum heap equal avoids resizing. The pause goal is a target the collector tries to meet by changing how much it collects each time, not a guarantee. A very low goal makes it collect in small pieces and can cost throughput.

## Common mistakes

- Copying tuning flags from an old article for a different Java version.
- Fixing a memory leak by raising the heap, which only delays the failure.
- Calling `System.gc()`.
- Changing several settings at once.
- Blaming the collector without reading the log; a long pause can be swapping or CPU throttling.

## What interviewers probe

Explain the generational idea and then one collector properly. For G1: equal regions, young collections that copy survivors, concurrent marking to find garbage in old regions, then mixed collections that reclaim the emptiest ones first. For ZGC: most work happens concurrently with the application using load barriers, so pauses do not grow with heap size. The judgement question is which you would choose, and the good answer starts with the latency target and heap size and ends with measuring under realistic load.

## Check yourself

**Your pauses are fine but CPU is high. Where do you look?** At allocation rate and how often collections and concurrent cycles run. A heap that is nearly full forces constant collecting; give it more room or keep less data alive.

**What does “stop the world” mean?** All application threads are halted at safe points so the collector can work on a consistent picture. Its effect on users shows in high latency percentiles rather than in the average.

## Practice

Write a program that allocates small objects in a loop and keeps one in a hundred in a list. Run it with `-Xmx256m -Xlog:gc` under G1, Parallel and ZGC, and read the pause times. Then stop clearing the list and watch old collections grow more frequent until it fails.

Learn to read one log line: the type of collection, memory before and after, the heap size and the duration. With those you can answer whether the problem is allocation rate, a growing live set or a heap that is simply too small.
