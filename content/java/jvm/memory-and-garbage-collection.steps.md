## 1
### Allocate: bump a pointer

Think of a **hotel housekeeping trolley** doing a corridor of 500 rooms. Cleaning is easy when guests keep checking out: the housekeeper simply works through rooms in order and, at day's end, needs nothing but a list of "rooms still occupied". Now imagine the alternative where every discarded towel has to be individually carried to the bin the moment it's dropped. Java chooses the first style: **allocating is trivially cheap, and cleaning (garbage collection) only deals with what is still alive**, which is usually a small fraction.

The caption: *"New objects go to the young generation very cheaply."* The picture shows one box: `roots (stacks and statics)`.

### Where things live

The JVM's memory (simplified):

| Area | Holds | Lifetime |
|---|---|---|
| **Heap** | All objects and arrays | Until unreachable, then collected by the GC |
| **Thread stacks** | Local variables and call frames (primitives and *references*) | Until the method returns |
| **Metaspace** (native memory) | Class metadata, method bytecode | Until the class loader is dropped |
| **Code cache** | JIT-compiled machine code | Managed by the JVM |
| **Direct buffers, thread stacks, GC structures, JNI** | Native memory outside the heap | Varies |

```java
void handle() {
    int count = 3;                        // stack (a primitive local)
    Order o = new Order(...);             // the reference `o` is on the stack; the Order object is on the heap
    List<Item> items = new ArrayList<>(); // same: reference on the stack, list and its array on the heap
}
```

When `handle()` returns, its stack frame disappears instantly, and the objects are now **unreachable**: nothing refers to them, and the garbage collector will reclaim them later.

### Allocation is a pointer bump

Most JVM heaps allocate new objects in a region called the **young generation**, specifically in an area called **Eden**. Each thread gets its own chunk of Eden (a **TLAB**, thread-local allocation buffer, a few hundred KB), so allocation needs no lock:

```
Eden (this thread's TLAB):
 [ used ........................ | free ................ ]
                                  ↑ top pointer

new Order()  →  start = top;  top += 48 bytes;  initialise fields;  return start
```

That's it: add to a pointer and compare with the limit, **about 10–20 machine instructions, a few nanoseconds**, comparable to stack allocation in C. Freed memory needs **no bookkeeping**: when Eden fills, a collection copies survivors out and the whole region is reset in one step (pointer back to the start).

Contrast with C's `malloc`/`free`, which searches for a free block of the right size and maintains free lists, typically 20–100 ns plus fragmentation.

So the popular advice "avoid allocating objects" is wrong for ordinary short-lived objects. A request creating 10,000 small objects costs perhaps 50 µs; and garbage that dies young costs the collector **nothing** (next step). It becomes a real cost only with *huge* allocation rates (GB/s), large objects, or objects that survive.

### How big is an object?

```
Object header: 12 bytes (with compressed class pointers) → rounded up to a multiple of 8
+ fields
```

| Object | Approx. size |
|---|---|
| `new Object()` | 16 bytes |
| `Integer` | 16 bytes |
| `String "hello"` | 24 (String) + 24 (byte[]: 16 header/length + 5 bytes rounded) = ~48 bytes |
| `ArrayList` (empty) | 24 bytes (+ 40 for the first 10-slot array) |
| `HashMap` with 1 entry | ~ 48 (map) + 80 (table of 16) + 32 (node) ≈ 160 bytes |
| `long[1000]` | 16 + 8,000 = 8,016 bytes |

Use JOL (Java Object Layout) or `jcmd GC.class_histogram` to measure. These numbers explain why a "small" 1 GB of data can need 3–5 GB of heap as objects: headers, references and padding.

**Compressed oops:** with heaps under ~32 GB the JVM stores references as 32-bit values (scaled by 8), halving pointer size. Cross 32 GB and every reference doubles to 64 bits: a 32 GB heap can hold *less* than a 31 GB one. Prefer more instances over a huge heap, or stay under the threshold.

### Reachability: who is alive?

The GC doesn't track "free" objects; it determines which are **reachable** by starting from the **GC roots** and following references:

```
Roots:   local variables and parameters on every thread stack
         static fields of loaded classes
         JNI references, active threads, class loaders, monitors...

roots ──▶ OrderService ──▶ List<Order> ──▶ Order #1 ──▶ Customer
                                       └─▶ Order #2
          (anything not reached from a root is garbage, no matter how tangled it is)
```

Consequences:

- **Cycles don't matter:** two objects pointing at each other but unreachable from roots are both garbage (unlike simple reference counting)
- **"Leaks" in Java** are objects that are still *reachable* but no longer needed: a static `Map` that grows forever, a listener never removed, a `ThreadLocal` in a pool thread, a cache without eviction, a class loader retained by a thread. The GC cannot free what you still reference
- Setting a local variable to `null` is rarely useful; the JIT already knows a variable is dead after its last use

### Reference strengths

| Reference | Collected when | Use |
|---|---|---|
| **Strong** (normal) | Never while reachable | Everything |
| **`SoftReference`** | The JVM needs memory (before `OutOfMemoryError`) | Memory-sensitive caches (largely replaced by Caffeine) |
| **`WeakReference`** | Next GC if only weakly reachable | `WeakHashMap`, canonicalising maps, listener registries |
| **`PhantomReference` / `Cleaner`** | After the object is finalised, to run cleanup | Releasing native resources (replacing the deprecated `finalize()`) |

### Large objects

Very large arrays (bigger than a fraction of a region/young gen) are allocated directly in the old generation (or as "humongous" objects in G1), bypassing the cheap young path, and their churn is costly. A service that allocates a fresh 50 MB buffer per request pays for it in GC time: reuse such buffers, stream instead, or size them smaller.

### What allocation looks like in numbers

Suppose a service handles 2,000 requests/second and each request allocates 200 KB of short-lived objects:

```
allocation rate = 2,000 × 200 KB = 400 MB/s
with a 1 GB young generation, Eden (~800 MB) fills every 2 seconds
```

Each fill triggers a **young collection** (next step), typically 5–30 ms. Allocation cost itself is negligible; the metric to watch is the **allocation rate** (MB/s) because it sets how often collections run.

### Reading the diagram

One box: `roots (stacks and statics)`. **Everything the collector considers alive is reachable from the roots in this box; objects allocated in Eden that the roots no longer reach are dead on arrival, at no cost.** Say which of these is a root: a local variable in a running method, a `static` field, or an object in a finished request.

### What an interviewer will push on

*"Why is object allocation fast in Java?"* "New objects go into a thread-local allocation buffer in Eden, so allocation is just bumping a pointer, a handful of instructions with no locking and no free-list search, and dead objects need no individual freeing because a collection copies out survivors and reclaims the whole region."

*"How does the GC decide what's garbage?"* "It traces reachability from GC roots: thread stacks, static fields and so on; anything not reachable is garbage, even if objects reference each other in a cycle. So Java 'leaks' are really unwanted references: unbounded maps, caches, listeners or thread-locals."

> **New words**
> - **Heap:** memory for objects, reclaimed by the GC.
> - **Young generation / Eden:** where new objects are allocated.
> - **TLAB:** a thread-local allocation buffer.
> - **GC root:** a starting point for reachability: stacks, statics.
> - **Reachable:** can be reached by following references from a root.
> - **Compressed oops:** 32-bit object references for heaps under 32 GB.
> - **Allocation rate:** MB of objects created per second.
> - **`WeakReference` / `SoftReference`:** references the GC may clear.

### Check yourself

**1. Why is allocation nearly as cheap as stack allocation?**
It's a pointer bump in a thread-local buffer, with no locking or free-list search.

**2. Can two objects referencing each other still be collected?**
Yes: if neither is reachable from a GC root, both are garbage.

## 2
### Survive: copy what lives

How the young generation is cleaned. The caption: *"A young collection pays for survivors, not garbage."* The picture adds `young (new objects)` and `old (survivors)`: `roots → young → old`.

### The generational hypothesis

Observation from decades of programs: **most objects die young**. A request's temporary strings, iterators, DTOs and boxed numbers are garbage in microseconds; only a few objects (caches, connection pools, sessions) live long. Plotted:

```
objects surviving
100% │█
     │█
     │█▄
     │█▄▃▂▁▁___________________
     └────────────────────────── age
      98% of objects die within their first GC cycle
```

So the heap is split by **age** (generations), and the young part is collected often and cheaply:

```
Heap
 ├── Young generation   (~20–60% of heap)
 │     ├── Eden           new objects
 │     ├── Survivor S0    objects that survived 1+ young collections
 │     └── Survivor S1    (the other one; the two swap roles)
 └── Old generation (tenured)   long-lived objects
```

### A young (minor) collection, step by step

1. Eden fills up; threads reach a **safepoint** and pause (a stop-the-world pause, **STW**)
2. The collector starts from the **roots** and marks reachable young objects (plus roots from old to young, tracked cheaply by a **card table**: old objects that were modified to point at young ones)
3. Every **live** object in Eden and the current survivor space is **copied** to the empty survivor space (or promoted to old, below). Their **age** counter increases by one
4. **Eden and the old survivor space are now entirely free**: reset the pointer to the start; no individual object is touched or freed
5. Application threads resume

```
Before:   Eden [ a b c d e f g h i j ]   S0 [ k l ]   S1 [ ]
roots reach: b, f, k            (everything else is garbage)
After:    Eden [ ]   S0 [ ]   S1 [ b f k ]          ← copied; ages incremented
```

The key economics: **the cost is proportional to the number of survivors, not to the amount of garbage.** If 800 MB of Eden contains 8 MB of live objects, the collector copies 8 MB and "frees" 792 MB for free. That's why a young collection of a multi-gigabyte young generation can take 5–20 ms, while a collector that had to visit every dead object would take seconds.

It also **compacts**: survivors end up contiguous, so the heap never fragments and allocation stays a pointer bump.

### Why two survivor spaces?

A copying collector needs an empty destination. Two survivor spaces alternate roles (**from** and **to**) each collection: live objects from Eden and "from" are copied to "to", then the roles swap. It's the classic **semi-space** copying algorithm applied to the youngest objects.

### How GC pause time behaves

| Factor | Effect on a young pause |
|---|---|
| **Number of live objects** (survivors) | Dominant: more survivors, longer copying |
| **Number of GC threads** | Parallel copying scales across cores |
| **Size of root set / thread stacks** | More threads and deeper stacks → more roots to scan |
| **Old-to-young pointers (card table)** | A write-heavy old generation increases scanning |
| **Young generation size** | Bigger young gen → fewer collections, similar per-collection cost if survivors are few |

Tuning insight: **making the young generation larger often reduces overall GC cost** because short-lived objects get more time to die before a collection, so fewer survive. Request-scoped garbage dies within milliseconds; if the young gen is so small that collections happen every 50 ms, some objects of an in-flight request get copied unnecessarily.

### What survives (and shouldn't)

Common causes of excess survivors, which cost copying and eventually promotion:

- Objects held for the duration of a slow request while a young collection happens (a 3-second request will have its objects survive several collections)
- Large per-request buffers or result lists
- Caches that churn: entries are added and evicted within seconds
- Thread-local or per-session data
- Retaining references longer than necessary (a `List` of results kept after use)

### Observing it

```
-Xlog:gc*:file=gc.log:time,uptime,level,tags        # unified GC logging (Java 9+)
```

A typical line:

```
[12.345s][info][gc] GC(41) Pause Young (Normal) (G1 Evacuation Pause) 612M->38M(1024M) 8.213ms
```

Reading it: before the collection the heap used 612 MB, after it 38 MB (so ~574 MB reclaimed), total committed heap 1,024 MB, and the pause lasted 8.2 ms. Survivor volume (38 MB here) drives the next step. Tools: `jstat -gc <pid> 1000`, JFR's GC events, GCeasy, and your metrics stack (Micrometer exposes `jvm.gc.pause`, `jvm.memory.used`, `jvm.gc.memory.allocated`).

### Reading the diagram

Three boxes: `roots (stacks and statics)`, `young (new objects)` and `old (survivors)`. **The arrow from young to old is the copy: only objects reached from the roots make the trip; the rest of the young box is wiped without being looked at.** Say which quantity a young collection's duration is proportional to.

### What an interviewer will push on

*"Why is the heap split into generations?"* "Because most objects die young. Collecting a small young region frequently is cheap because the collector only copies the few survivors out and reclaims the rest wholesale, and it avoids scanning the large, mostly stable old generation each time."

*"What determines how long a young GC pause is?"* "Mainly the amount of live data it must copy, plus root scanning and old-to-young references, not the amount of garbage. That's why lots of short-lived garbage is cheap while lots of survivors is expensive."

> **New words**
> - **Generational hypothesis:** most objects die young.
> - **Minor / young collection:** collecting only the young generation.
> - **Survivor space:** where objects that survived one collection wait.
> - **Stop-the-world (STW):** application threads paused for GC.
> - **Safepoint:** a point where threads can be safely paused.
> - **Card table:** tracks old-to-young references.
> - **Evacuation / copying:** moving live objects to a new area.
> - **Compaction:** packing live objects together.

### Check yourself

**1. In a young collection, what is the cost proportional to?**
The number (and size) of surviving live objects, not the amount of garbage.

**2. Why does compaction keep allocation fast?**
Free space stays contiguous, so allocation remains a pointer bump.

## 3
### Promote: old generation

Objects that keep surviving move on. The caption: *"Long-lived objects move on and are collected less often."* The picture's last box: `unreachable (reclaimed)`.

### Promotion

Each time an object survives a young collection its **age** increases. When it reaches the **tenuring threshold** (default up to 15, adaptively lowered), or when survivor space overflows, the object is **promoted** to the **old generation**:

```
Eden → S0 → S1 → S0 → ... (age 1, 2, 3 ...) → Old generation (tenured)
```

The old generation holds long-lived data: caches, connection pools, session stores, Spring beans, loaded reference data. It is larger and collected **far less often**, because (a) most of its contents are alive so collecting it yields little, and (b) scanning it is expensive.

### Premature promotion

If the young generation is too small or objects live slightly longer than a collection interval, short-lived data gets **promoted** to old, where it dies later and fills the old generation with garbage ("nepotism" can even keep dead young objects alive when referenced from dead old ones). Symptoms: old generation grows steadily between full collections; frequent "old gen" collections; promotion rate (MB/s) is high.

Example: a request handler takes 800 ms and allocates 200 MB/s; young collections happen every 500 ms. Most in-flight request data survives at least one collection, and a few survive two, going straight to old: constant churn of promoted garbage that only a costly old-generation collection can reclaim.

Fixes: larger young generation, shorter-lived request state, fewer large temporary structures, don't hold results in memory while waiting on slow downstream calls.

### Cleaning the old generation

The old generation is collected by algorithms that are **mostly concurrent** in modern collectors:

1. **Mark:** trace from the roots, marking live objects. Concurrent collectors do most of this while the application keeps running (a short initial and final pause)
2. **Sweep or compact:** reclaim dead objects' space. Compaction moves survivors together to eliminate fragmentation (needs updating all references: expensive unless done concurrently by clever means)

| Event | Scope | Pause |
|---|---|---|
| **Young (minor)** | Young generation only | Short STW, ms |
| **Mixed** (G1) | Young plus the old regions with most garbage | Short STW |
| **Concurrent cycle** (G1/ZGC) | Mark the whole heap alongside the application | Brief pauses |
| **Full GC** | The entire heap, stop-the-world | Long: seconds on big heaps; a failure mode, not a goal |

A **Full GC** usually means the collector fell behind: the old generation filled before concurrent work finished, or fragmentation made it impossible to find room for a large object. In logs, "Pause Full (Allocation Failure)" is the one to hunt down.

### Metaspace and other areas

- **Metaspace** (since Java 8, replacing PermGen) holds class metadata in native memory, sized dynamically up to a limit (`-XX:MaxMetaspaceSize`, unlimited by default). It grows when many classes are loaded (dynamic proxies, repeated deployments in an app server that leaks class loaders). Collected when class loaders become unreachable
- **Thread stacks**: `-Xss` × number of threads (platform)
- **Direct byte buffers** (NIO, Netty): off-heap, limited by `-XX:MaxDirectMemorySize`
- **Code cache**, **GC data structures** (remembered sets can use 5–20% of heap), **symbol tables**

Process memory = heap + metaspace + code cache + thread stacks + direct buffers + GC overhead + native libraries. That's why a container with a 2 GB limit shouldn't have `-Xmx2g` (the JVM-in-containers lesson).

### OutOfMemoryError: which one?

| Message | Meaning |
|---|---|
| `Java heap space` | Live data exceeds the heap (a leak, or genuinely too much data) |
| `GC overhead limit exceeded` | Spending >98% of time in GC recovering <2%: effectively out of memory |
| `Metaspace` | Too many classes (leaked class loaders, runaway proxy generation) |
| `unable to create native thread` | OS can't allocate another thread: too many threads, or process limits |
| `Direct buffer memory` | Off-heap buffers exhausted |
| `Requested array size exceeds VM limit` | Array larger than ~2³¹ elements |
| Container **OOMKilled** (exit code 137) | Not a Java error: the *kernel* killed the process for exceeding the container limit |

Set `-XX:+HeapDumpOnOutOfMemoryError -XX:HeapDumpPath=/dumps` in production so a failure leaves evidence (the profiling lesson uses it).

### A leak, step by step

```java
class Registry {
    private static final Map<String, Session> SESSIONS = new HashMap<>();     // static: a GC root
    static void open(String id) { SESSIONS.put(id, new Session(id)); }
    // close() never removes the entry
}
```

Each session survives forever: young → survivor → **old** → the old generation grows until the heap is full, Full GCs run back to back reclaiming nothing, and eventually `OutOfMemoryError`. The graph of "heap used after each GC" climbs like a staircase. The cure is fixing the reference, not enlarging the heap (which only delays the crash).

### Quantities to monitor

| Metric | Healthy shape | Warning sign |
|---|---|---|
| Heap used **after** each GC (live set) | Flat sawtooth baseline | Baseline rises over hours |
| Allocation rate (MB/s) | Steady with load | Sudden jumps after a deploy |
| Young GC pause (p99) | A few ms to tens of ms | Hundreds of ms |
| Promotion rate (MB/s) | Low | Rising |
| Full GC count | 0 | Any in steady state |
| GC time share | < 5% | > 10% |
| Metaspace used | Plateaus after start-up | Keeps growing |

### The whole answer, in one minute

> "Objects are allocated by bumping a pointer in a thread-local buffer in Eden, so allocation is nearly free. The GC finds garbage by tracing reachability from roots, thread stacks and statics, so cycles don't matter, and Java leaks are unwanted references like unbounded maps or listeners. Because most objects die young, the heap is generational: young collections copy the few survivors into a survivor space and reclaim the rest wholesale, so their cost is proportional to live data, not garbage, and they compact for free. Objects that survive repeatedly are promoted to the old generation, which is collected less often and, in modern collectors, mostly concurrently; a Full GC is a stop-the-world failure signal. Watch live set after GC, allocation and promotion rates, pause times and Metaspace, and diagnose OutOfMemoryErrors by their message, remembering the process footprint exceeds the heap."

### Reading the diagram

Four boxes: `roots (stacks and statics)`, `young (new objects)`, `old (survivors)` and `unreachable (reclaimed)`. **Dead objects fall out of the picture from both the young and old boxes: young garbage is dropped on every minor collection, old garbage waits for the slower concurrent cycle.** Say what a rising "heap used after GC" baseline over a day indicates.

### What an interviewer will push on

*"What's promotion and why does premature promotion hurt?"* "Objects surviving enough young collections move to the old generation. If the young generation is too small or request data lives just longer than a collection interval, short-lived garbage gets promoted and must be cleaned by costlier old-generation collections, raising pause times and risking Full GC."

*"The heap keeps growing until OutOfMemoryError. What do you do?"* "Check whether the live set after GC grows steadily, which means a leak; take a heap dump, ideally via `HeapDumpOnOutOfMemoryError`, and find the dominator holding the memory, such as a static map or cache. Raising the heap just postpones the failure."

> **New words**
> - **Promotion / tenuring:** moving surviving objects to the old generation.
> - **Old (tenured) generation:** long-lived objects.
> - **Full GC:** a stop-the-world collection of the whole heap.
> - **Concurrent marking:** tracing live objects while the application runs.
> - **Metaspace:** native memory for class metadata.
> - **Premature promotion:** short-lived data promoted too early.
> - **Live set:** data still reachable after a collection.
> - **OOMKilled:** a container killed by the kernel for exceeding its memory limit.

### Check yourself

**1. What does a growing "heap used after GC" baseline suggest?**
A memory leak: objects remain reachable and the live set keeps increasing.

**2. Why is `-Xmx` equal to the container limit a mistake?**
Non-heap memory (metaspace, stacks, buffers, code cache) also counts toward the limit, so the process gets OOMKilled.
