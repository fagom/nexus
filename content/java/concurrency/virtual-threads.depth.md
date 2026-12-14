## Going deeper

Virtual threads are daemon threads with priority fixed, and creating a million is feasible because their stacks live on the heap and grow as needed. Deep stacks still cost memory, and more live tasks mean more live objects for the collector. Libraries that block in native code hold the carrier. CPU-bound tasks do not yield voluntarily at any time slice, so a few can monopolise the carriers. Observe pinning with the JDK's flight recorder events.

## Harder questions, answered

**Do you still need reactive programming?** Less often. It remains useful for streaming with backpressure; for request and response, blocking code on virtual threads is simpler.

**What limits throughput after switching?** Usually the database pool or a downstream rate limit, which were previously hidden behind the thread pool size.
