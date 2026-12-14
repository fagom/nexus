## The collectors

| Collector | Optimises | Typical use |
|---|---|---|
| Serial | footprint | small containers, one core |
| Parallel | throughput | batch jobs |
| G1 (default) | balance, pause target | most services |
| ZGC | very short pauses | latency-sensitive, large heaps |

Generational ZGC arrived in Java 21 and applies the young/old idea to ZGC.

## Decisions and trade-offs

Start with the default and the right heap size. `-XX:MaxGCPauseMillis` tells G1 the target; it is a goal, not a promise. ZGC needs headroom: if allocation outruns collection, threads stall.

## How it fails

- Small containers may silently get the Serial collector, because the JVM chooses by available CPU and memory.
- Copying old flags from a blog into a new JDK: options are removed or change meaning.
- Tuning the collector when the real problem is an allocation hot spot or a leak.

## At large companies

- Netflix reported switching by default from G1 to Generational ZGC on JDK 21 and later, with more than half of its critical streaming video services running that way at the time of writing.
- A Netflix talk in 2023 attributed a 20% CPU improvement from Java 8 to 17 mostly to better G1.
- LinkedIn's Java 11 migration report, covering over 1,000 applications, noted G1 in use by 80% of them, and that no application it tested got slower after the upgrade.

The common thread: upgrading the JDK is often the cheapest performance work available.

## In production

Canary any collector change and compare p99 latency, CPU and resident memory, not only pause times.
