## 1
### Collect: fold into a container

Think of **packing a school bag** from a pile of items. You need three things: an empty bag to start (create), a rule for putting each item in (add), and, if two helpers each packed a bag, a way to merge their bags into one (combine). A **`Collector`** in Java is exactly that three-part recipe for gathering a stream's elements into a result.

The caption: *"A collector describes how to create, add and combine."* The picture shows one box: `elements (source)`.

### The built-in collectors

You rarely write one; `java.util.stream.Collectors` provides the common ones:

```java
List<String> names = orders.stream().map(Order::customer).collect(Collectors.toList());     // mutable ArrayList
List<String> names2 = orders.stream().map(Order::customer).toList();                         // unmodifiable (Java 16+)
Set<String> unique = orders.stream().map(Order::city).collect(Collectors.toSet());
String csv = orders.stream().map(Order::city).collect(Collectors.joining(", ", "[", "]"));   // "[Pune, Delhi]"
long count = orders.stream().collect(Collectors.counting());
long totalPaise = orders.stream().collect(Collectors.summingLong(Order::totalPaise));
double avg = orders.stream().collect(Collectors.averagingLong(Order::totalPaise));
var stats = orders.stream().collect(Collectors.summarizingLong(Order::totalPaise));          // count, sum, min, max, average
Map<Long, Order> byId = orders.stream().collect(Collectors.toMap(Order::id, Function.identity()));
```

Careful with `toMap`: if two elements produce the same key it throws `IllegalStateException: Duplicate key`. Provide a **merge function** when duplicates are possible:

```java
Map<String, Long> totalByCity = orders.stream().collect(
        Collectors.toMap(Order::city, Order::totalPaise, Long::sum));        // duplicates: add the values
```

Also, `toMap` rejects null values. And to choose the map type: `toMap(k, v, merge, TreeMap::new)`.

### The three-part contract (what a Collector really is)

```java
interface Collector<T, A, R> {
    Supplier<A>          supplier();      // 1. create an empty container                 (new ArrayList<>())
    BiConsumer<A, T>     accumulator();   // 2. add one element to the container          (list.add(x))
    BinaryOperator<A>    combiner();      // 3. merge two containers (for parallel runs)  (left.addAll(right))
    Function<A, R>       finisher();      // 4. convert the container to the final result (often identity)
    Set<Characteristics> characteristics();
}
```

Writing your own, for example collecting into an immutable list:

```java
Collector<String, List<String>, List<String>> toFrozenList = Collector.of(
        ArrayList::new,                       // supplier
        List::add,                            // accumulator
        (a, b) -> { a.addAll(b); return a; }, // combiner
        List::copyOf);                        // finisher
```

Why three parts and not just "add"? Because of **parallelism**: the library may split the source into chunks, give each chunk its own empty container (supplier), fill it (accumulator), then merge containers pairwise (combiner). Each thread works on its *own* container, so no locks are needed, which is why a correct collector is **thread-safe by construction**, whereas `forEach(list::add)` on a shared list is a race.

### Why `collect` instead of `forEach` + a list

```java
// Wrong in parallel: ArrayList isn't thread-safe; elements get lost or an exception is thrown
List<String> out = new ArrayList<>();
orders.parallelStream().forEach(o -> out.add(o.customer()));

// Right
List<String> out2 = orders.parallelStream().map(Order::customer).toList();
```

### `reduce` versus `collect`

| | `reduce` | `collect` |
|---|---|---|
| For | Immutable values: numbers, strings (each step makes a new value) | **Mutable containers** (lists, maps, builders) |
| Cost of strings | `reduce("", String::concat)` is O(n²): copies on every step | `Collectors.joining()` uses a `StringBuilder`: O(n) |
| Parallel | Fine for associative operations | Container per thread, then merged |

Rule: **use `reduce` for values, `collect` for containers.**

### `partitioningBy`: a yes/no split

```java
Map<Boolean, List<Order>> split = orders.stream().collect(Collectors.partitioningBy(o -> o.totalPaise() >= 100_000));
split.get(true);      // big orders
split.get(false);     // small orders (the map always contains both keys, even if one list is empty)
```

### Reading the diagram

One box: `elements (source)`. **The source supplies elements one by one; the collector's three methods decide where each lands and how partial results join.** Say which of the collector's parts a parallel run needs that a sequential run does not.

### What an interviewer will push on

*"How does a `Collector` work?"* "It's four functions: a supplier creates an empty mutable container, an accumulator folds one element into it, a combiner merges two containers (used when a parallel stream split the work), and a finisher converts the container to the final result."

*"Why not add to an outside list from `forEach`?"* "That mutates shared state, which is a data race in parallel streams and obscures intent even sequentially. A collector gives each thread its own container and merges them safely."

> **New words**
> - **Collector:** a recipe for gathering stream elements into a result.
> - **Supplier / accumulator / combiner / finisher:** the collector's four functions.
> - **`toMap` merge function:** resolves duplicate keys.
> - **`partitioningBy`:** splits into true and false groups.
> - **Mutable reduction:** accumulating into a mutable container.
> - **Container:** the intermediate structure a collector fills.
> - **Characteristics:** hints such as `CONCURRENT`, `UNORDERED`, `IDENTITY_FINISH`.

### Check yourself

**1. What happens when `toMap` meets two elements with the same key and no merge function?**
It throws `IllegalStateException` for the duplicate key.

**2. Why does a collector need a combiner?**
Parallel runs fill separate containers that must be merged.

## 2
### Downstream: aggregate per group

The most useful collector. The caption: *"`groupingBy(key, counting())` counts in one pass."* The picture adds `split (fork join)` and `combine (partial results)`: `elements → split → combine`.

### groupingBy

*"How many paid orders per city?"* Grouping is the stream equivalent of SQL's `GROUP BY`:

```java
Map<String, List<Order>> byCity = orders.stream().collect(Collectors.groupingBy(Order::city));
// {Pune=[o1, o4], Delhi=[o2], Mumbai=[o3, o5]}     the default downstream is toList()
```

The first argument, the **classifier**, picks the group key. The second, optional argument, the **downstream collector**, says what to do with each group's elements:

```java
Map<String, Long> countByCity = orders.stream()
        .collect(Collectors.groupingBy(Order::city, Collectors.counting()));
// {Pune=2, Delhi=1, Mumbai=2}

Map<String, Long> revenueByCity = orders.stream()
        .collect(Collectors.groupingBy(Order::city, Collectors.summingLong(Order::totalPaise)));

Map<String, Double> avgByCity = orders.stream()
        .collect(Collectors.groupingBy(Order::city, Collectors.averagingLong(Order::totalPaise)));

Map<String, Set<String>> customersByCity = orders.stream()
        .collect(Collectors.groupingBy(Order::city, Collectors.mapping(Order::customer, Collectors.toSet())));

Map<String, Optional<Order>> biggestByCity = orders.stream()
        .collect(Collectors.groupingBy(Order::city, Collectors.maxBy(comparingLong(Order::totalPaise))));
```

Everything is done in **one pass** over the data with no intermediate lists per group (when the downstream is `counting` or `summing`, only a running number per city is kept).

A worked trace for `groupingBy(city, counting())` over `[Pune, Delhi, Pune, Mumbai, Mumbai]`:

```
element  → group key   → running counts
Pune     → Pune        → {Pune=1}
Delhi    → Delhi       → {Pune=1, Delhi=1}
Pune     → Pune        → {Pune=2, Delhi=1}
Mumbai   → Mumbai      → {Pune=2, Delhi=1, Mumbai=1}
Mumbai   → Mumbai      → {Pune=2, Delhi=1, Mumbai=2}
```

### Nested grouping

```java
Map<String, Map<Status, Long>> cityThenStatus = orders.stream().collect(
        Collectors.groupingBy(Order::city,
            Collectors.groupingBy(Order::status, Collectors.counting())));
// {Pune={PAID=2}, Delhi={NEW=1}, Mumbai={PAID=1, NEW=1}}
```

Choose the map type and keep keys sorted: `groupingBy(Order::city, TreeMap::new, Collectors.counting())`.

### Useful downstream collectors

| Downstream | Result per group |
|---|---|
| `counting()` | number of elements |
| `summingInt/Long/Double(f)` | sum |
| `averagingX(f)` | average |
| `minBy(cmp)` / `maxBy(cmp)` | `Optional` of extreme |
| `mapping(f, downstream)` | transform, then collect |
| `filtering(p, downstream)` | filter *inside* each group (keeps empty groups) |
| `flatMapping(f, downstream)` | flatten, then collect |
| `collectingAndThen(downstream, f)` | post-process the result (e.g. make unmodifiable) |
| `reducing(identity, f, op)` | custom fold |
| `teeing(c1, c2, merge)` | two collectors, one pass |
| `summarizingLong(f)` | all statistics at once |

`filtering` versus a `filter` before grouping: `filter` before `groupingBy` drops groups that end up empty; `filtering` as a downstream **keeps** the group with an empty result, which matters when you want a `0` entry for every city.

### Top-N per group

```java
Map<String, List<Order>> top2ByCity = orders.stream().collect(
    Collectors.groupingBy(Order::city,
        Collectors.collectingAndThen(Collectors.toList(),
            list -> list.stream().sorted(comparingLong(Order::totalPaise).reversed()).limit(2).toList())));
```

### The SQL parallel

```sql
SELECT city, COUNT(*) AS n, SUM(total) AS revenue FROM orders WHERE status = 'PAID' GROUP BY city ORDER BY n DESC;
```

```java
orders.stream().filter(PAID)
      .collect(groupingBy(Order::city, teeing(counting(), summingLong(Order::totalPaise), CityStats::new)))
      .entrySet().stream().sorted(comparing((Map.Entry<String, CityStats> e) -> e.getValue().n()).reversed())...
```

When the data is in a database, let SQL do it; the Java form is for in-memory data (cached results, API responses, files).

### Grouping results are plain maps

The result is a `HashMap` by default: unordered, mutable, and not thread-safe. To iterate in a defined order, pass `TreeMap::new` or `LinkedHashMap::new`, or sort the entry stream afterwards. Treat it as read-only unless you made it deliberately.

### Reading the diagram

Three boxes: `elements (source)`, `split (fork join)` and `combine (partial results)`. **The middle box cuts the source into parts; the last box merges each part's per-group counts into the final map, so the same downstream collector must be able to combine two partial answers.** Say how `counting()` would combine `{Pune=1}` and `{Pune=2, Delhi=1}`.

### What an interviewer will push on

*"How do you count orders per city with streams?"* "`collect(Collectors.groupingBy(Order::city, Collectors.counting()))`: the classifier picks the key and the downstream collector aggregates each group in a single pass, like `GROUP BY` in SQL."

*"Difference between `filter` before `groupingBy` and `Collectors.filtering`?"* "Filtering before grouping removes elements, so groups with no matches disappear; `filtering` as a downstream filters within each group and keeps the group with an empty result."

> **New words**
> - **`groupingBy`:** collects elements into a map keyed by a classifier.
> - **Classifier:** the function giving each element's group key.
> - **Downstream collector:** the collector applied inside each group.
> - **`mapping` / `filtering` / `flatMapping`:** collectors wrapping others.
> - **`teeing`:** two collectors combined in one pass.
> - **`collectingAndThen`:** applies a finishing function to a collector's result.
> - **Aggregation:** reducing many values to a summary.

### Check yourself

**1. What does `groupingBy(Order::city)` return with no downstream?**
A `Map<String, List<Order>>`: each city mapped to its list of orders.

**2. Which downstream collector gives the number of elements in each group?**
`Collectors.counting()`.

## 3
### Parallel: shared pool

The tempting switch: `.parallelStream()`. The caption: *"Splitting has a cost, and the threads are everyone's."* The picture's last box: `map (grouped)`, the merged result.

### What `parallel()` does

```java
long n = orders.parallelStream().filter(PAID).count();
// or: orders.stream().parallel()...
```

Mechanics (**fork/join**):

1. The source is split by a **Spliterator** into smaller chunks, recursively, until chunks are small enough
2. Chunks are processed on worker threads from the **common ForkJoinPool**
3. Partial results are **combined** (the collector's combiner / reduce's operator)

```
           [ 1 ... 1,000,000 ]
          /                    \
   [1..500k]                [500k..1M]       ← split
    /     \                   /     \
 [..250k][..500k]         [..750k][..1M]
    ↓       ↓                ↓        ↓       ← each chunk computed on some thread
   sum     sum              sum      sum
     \     /                  \      /
      sum                      sum            ← combine
              \              /
                  total
```

The pool has `Runtime.availableProcessors() - 1` worker threads by default (the calling thread helps too).

### When it helps

Parallelism wins only when **all** of these hold:

1. **Enough work:** a rule of thumb (Brian Goetz) is N × Q > 10,000, where N is the element count and Q is the per-element cost in operations. 1,000 trivial elements: slower in parallel. 1 million elements with heavy CPU work each: faster.
2. **CPU-bound** work, not I/O waiting
3. **Cheap to split and merge:** `ArrayList`, arrays and `IntStream.range` split perfectly; `LinkedList`, `Stream.iterate` and `BufferedReader.lines` split poorly
4. **Independent elements:** no shared mutable state, no ordering dependency
5. **Idle cores:** nothing else is using the CPUs

Typical results for summing 10 million numbers: sequential ~10 ms, parallel on 8 cores ~3 ms; for 1,000 numbers: sequential ~2 µs, parallel ~100 µs (the fork/join overhead dwarfs the work).

### Why it's dangerous on a server

The crux of the caption: *"the threads are everyone's."* All parallel streams in the JVM share **one common pool** of (cores − 1) threads. In a web service:

- Request A starts a parallel stream that makes a **blocking call** (database, HTTP) per element. It occupies pool threads while waiting
- Request B, in a completely different part of the app, also uses `parallelStream()` or `CompletableFuture.supplyAsync` (which defaults to the same pool). Its tasks queue behind A's
- Latency of unrelated endpoints rises; in the worst case all threads are blocked and the pool starves: the service looks hung while CPU shows idle

Example: 8-core server, 7 common-pool workers. One slow call (2 s) per element across a 100-element parallel stream from one request keeps all 7 busy for 100 × 2 s / 8 ≈ 25 s. Every other parallel stream in the process waits for that.

Other hazards:

| Hazard | Why |
|---|---|
| **Shared mutable state** | Adding to a plain `ArrayList`, incrementing a field: data races, lost updates, exceptions |
| **Ordering assumptions** | `forEach` order is undefined; `findFirst` and `limit` on ordered streams are costly; use `forEachOrdered` / `findAny` when you can |
| **Non-associative reductions** | `reduce(0, (a, b) -> a - b)` gives different answers depending on how chunks combine |
| **Thread context lost** | Security context, transaction, MDC log ids aren't carried to pool threads |
| **Exceptions** | One failing element's exception surfaces from the terminal operation, others keep running |
| **Hard to size** | You don't control the thread count per request |
| **Memory** | Each task holds its chunk and partial results |

### Controlling it

You *can* run a parallel stream in a **custom** ForkJoinPool (by submitting the whole pipeline to that pool), but it's a non-obvious, implementation-dependent trick. A clearer approach for server code:

```java
ExecutorService pool = Executors.newFixedThreadPool(8);                    // a pool YOU own and size
List<CompletableFuture<Result>> futures = items.stream()
        .map(i -> CompletableFuture.supplyAsync(() -> callRemote(i), pool))
        .toList();
List<Result> results = futures.stream().map(CompletableFuture::join).toList();
```

For blocking I/O per element, use virtual threads (Java 21) with an executor per task; that is the modern answer and keeps CPU-bound pools separate. The concurrency track covers executors and virtual threads in depth.

Or set the common pool size: `-Djava.util.concurrent.ForkJoinPool.common.parallelism=N` (global, affects everything).

### A measuring discipline

1. Write the sequential version first; make it correct and clear
2. **Profile**: is this pipeline actually the bottleneck?
3. Try `parallel()` and measure with realistic data (JMH, not a one-off `System.nanoTime`)
4. Check the effect on the **whole system**, with load, not just this one call
5. Keep it only if the gain is real and the code is safe (stateless, associative, non-blocking)

Many teams ban `parallelStream()` in request-handling code by convention, and permit it in offline batch jobs where the whole machine is theirs.

### Parallel-friendly rules

- Use stateless, non-interfering, **associative** operations
- Prefer `collect`, `reduce`, `sum`, `count` over `forEach` with effects
- Use primitive streams to avoid boxing overhead
- Make sources splittable: `ArrayList`, arrays, `IntStream.range`, `HashSet` (good); `LinkedList`, `iterate` (poor)
- Avoid `sorted` and `distinct` on large parallel streams (they need coordination) unless required
- Use `unordered()` when order doesn't matter, so `limit`/`distinct` can be cheaper
- Never block inside pipeline lambdas that run on the common pool

### Alternatives for scale

| Need | Better tool |
|---|---|
| Speed up CPU-heavy batch work on one machine | `parallelStream()` in an offline job, or your own `ForkJoinPool` |
| Many blocking calls | Virtual threads or a bounded executor with `CompletableFuture` |
| Many machines | Spark, Flink, or a message queue with consumer groups |
| Aggregations over big data | The database |
| Reactive back-pressure | Reactor / RxJava |

### The whole answer, in one minute

> "A collector is a recipe of supplier, accumulator, combiner and finisher; the built-ins give me lists, sets, maps, joins and statistics, and `groupingBy` with a downstream collector such as `counting` or `summingLong` is the in-memory `GROUP BY`, computed in one pass. I use `toMap` with a merge function when keys can repeat, `partitioningBy` for a yes/no split, and `collect` rather than mutating an outside list. `parallel()` splits the source with fork/join and merges partial results, which only pays off for large, CPU-bound, splittable and independent work. On a server it's risky because every parallel stream shares one common pool: one pipeline making blocking calls can starve the rest of the application. I measure first, avoid shared state, and for I/O use a bounded executor or virtual threads instead."

### Reading the diagram

Four boxes: `elements (source)`, `split (fork join)`, `combine (partial results)` and `map (grouped)`. **The first three are the parallel machinery shared by the whole JVM; the last is the finished grouped map produced after combining.** Say what one blocking HTTP call inside the split stage does to every other parallel stream in the process.

### What an interviewer will push on

*"When should you use parallel streams?"* "For large, CPU-bound, easily splittable data with independent, stateless operations, where measurement shows a speedup. Not for small data, I/O or blocking calls, ordered or stateful logic, or shared mutable state."

*"Why can parallel streams hurt a web server?"* "They all run on the shared common ForkJoinPool, sized to roughly the core count, so one request's long or blocking work can occupy the threads and delay every other parallel stream or default `CompletableFuture` in the process. Server code should use its own bounded executors or virtual threads."

> **New words**
> - **Parallel stream:** a stream processed by several threads.
> - **Fork/join:** split work into subtasks, run them, merge the results.
> - **Common pool:** the JVM-wide `ForkJoinPool`.
> - **Spliterator:** the object that splits a source for parallel traversal.
> - **Associative:** `(a op b) op c == a op (b op c)`.
> - **Pool starvation:** all threads blocked, so queued work waits.
> - **Virtual threads:** lightweight threads for blocking I/O (Java 21).
> - **N × Q rule:** elements × per-element cost, as a rough guide.

### Check yourself

**1. What is the default size of the common ForkJoinPool?**
About the number of CPU cores minus one worker threads (the caller also participates).

**2. Why is `reduce(0, (a, b) -> a - b)` unsafe in a parallel stream?**
Subtraction isn't associative, so the result depends on how chunks are split and combined.
