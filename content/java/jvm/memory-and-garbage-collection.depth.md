## Going deeper

Objects are allocated in thread-local buffers, which is why allocation is cheap. References from old to young objects are tracked so a young collection need not scan the old generation. Soft references are cleared under memory pressure, weak ones at the next collection once no strong reference remains. Escape analysis can avoid allocating objects that never leave a method. Object headers and padding make small objects proportionally expensive.

## Harder questions, answered

**How do you find a leak?** Compare two heap histograms or dumps under the same load, look at what grew, then follow the path to a GC root to see who holds it.

**Heap is stable but the process grows. Why?** Native memory: thread stacks, direct buffers, metaspace or a library. Native Memory Tracking shows the JVM's share.

## A worked example

```java
class Sessions {
    private static final Map<String, Session> CACHE = new HashMap<>();
    static void add(Session s) { CACHE.put(s.id(), s); }
}
```

Nothing ever removes an entry. The map is reachable from a static field, so every session is reachable, and the collector is right to keep them. Memory after each old collection climbs steadily until the process fails. The fix is a bounded cache with expiry, for example Caffeine with `maximumSize` and `expireAfterAccess`.

To confirm it, take two heap dumps some time apart and open them in Eclipse MAT. The dominator view shows which object keeps the most memory alive, and the path to a GC root shows why.

## Common mistakes

- Thinking Java cannot leak. It leaks whatever stays reachable.
- Listeners and callbacks that are added and never removed.
- `ThreadLocal` values in long-lived pool threads.
- Loading a whole result set or file into a list.
- Using finalizers for cleanup. Use try-with-resources.
- Setting variables to `null` by habit, which rarely helps.

## What interviewers probe

Expect stack against heap, what counts as a GC root (local variables of live threads, static fields, JNI references) and why the young generation is collected by copying while old space is compacted less often. Know the common errors and what each points to: “Java heap space” means the heap is full, “Metaspace” means too many classes, “unable to create native thread” means an operating system limit. You may be asked how weak and soft references differ; weak ones are cleared at the next collection once nothing else refers to the object, soft ones when memory is tight.

## Check yourself

**Are cycles of objects collected?** Yes. Collection is based on reachability from roots, not on counting references, so two objects that refer only to each other are garbage.

**Does allocating less matter if allocation is cheap?** Yes, in hot paths: fewer collections, less promotion and less cache traffic. Measure with a profiler's allocation view before rewriting anything.

## Practice

Write the leaking cache shown above, run it with `-Xmx128m -XX:+HeapDumpOnOutOfMemoryError` and open the dump in a tool. Find the field that holds the memory by following the path to a root. Then fix it with a bounded map and confirm that used memory after collection stays level.

Having done this once, you can describe a real method for finding a leak: watch the floor after collections, take dumps, compare and follow the references.

## In one minute

Objects are born in the young generation, most die there and survivors are promoted. Collection follows reachability from roots, so a leak is anything you still refer to and no longer need. Watch the memory left after old collections.
