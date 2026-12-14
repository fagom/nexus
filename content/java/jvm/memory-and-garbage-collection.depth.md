## Going deeper

Objects are allocated in thread-local buffers, which is why allocation is cheap. References from old to young objects are tracked so a young collection need not scan the old generation. Soft references are cleared under memory pressure, weak ones at the next collection once no strong reference remains. Escape analysis can avoid allocating objects that never leave a method. Object headers and padding make small objects proportionally expensive.

## Harder questions, answered

**How do you find a leak?** Compare two heap histograms or dumps under the same load, look at what grew, then follow the path to a GC root to see who holds it.

**Heap is stable but the process grows. Why?** Native memory: thread stacks, direct buffers, metaspace or a library. Native Memory Tracking shows the JVM's share.
