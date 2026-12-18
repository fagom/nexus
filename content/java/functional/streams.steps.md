## 1
### Pipeline: source, stages, result

Think of a **dosa stall's assembly line**. Batter comes in at one end (the source). One person spreads it (a stage), the next adds masala (a stage), the last plates it (the result). Nobody holds all the dosas at once; each passes along, one at a time, and the customer at the end gets the finished plate. A Java **stream** is such a line for data: you describe the stages, and elements flow through them.

The caption: *"Describe what you want rather than how to loop."* The picture shows one box: `source (orders)`.

### The same task, two styles

*Total value of paid orders over ₹1,000, in rupees.*

```java
// Imperative: how, step by step
long total = 0;
for (Order o : orders) {
    if (o.status() == Status.PAID && o.totalPaise() > 100_000) {
        total += o.totalPaise();
    }
}
long rupees = total / 100;

// Declarative: what
long rupees2 = orders.stream()
        .filter(o -> o.status() == Status.PAID)
        .filter(o -> o.totalPaise() > 100_000)
        .mapToLong(Order::totalPaise)
        .sum() / 100;
```

Both give the same answer. The stream reads like the sentence you'd say aloud: *take the orders, keep paid ones, keep big ones, take the total, add up*. The loop forces the reader to mentally run it to understand it.

### The three parts of every pipeline

```
 source          →   intermediate operations (0 or more)   →   terminal operation (exactly 1)
orders.stream()      .filter(...)  .map(...)  .sorted()          .collect(...)  .sum()  .count()  .forEach(...)
```

1. **Source:** where elements come from: `list.stream()`, `Arrays.stream(arr)`, `Stream.of(a, b, c)`, `Files.lines(path)`, `IntStream.range(0, 10)`, `Stream.iterate(1, x -> x * 2)`, `random.ints()`, a map's `entrySet().stream()`
2. **Intermediate operations:** each returns *another stream*: `filter`, `map`, `flatMap`, `distinct`, `sorted`, `limit`, `skip`, `peek`, `takeWhile`, `dropWhile`, `mapToInt`, `boxed`
3. **Terminal operation:** produces a result or an effect and ends the pipeline: `collect`, `toList`, `forEach`, `reduce`, `count`, `sum`, `min`, `max`, `anyMatch`, `allMatch`, `noneMatch`, `findFirst`, `findAny`

A stream is **not a collection**: it stores nothing. It is a *view of a computation* over a source. And it's **single-use**: after a terminal operation, the stream is consumed.

```java
Stream<Order> s = orders.stream();
s.count();
s.count();                      // IllegalStateException: stream has already been operated upon or closed
```

### The key operations, with examples

Sample data: `orders = [ (id 1, PAID, 250000), (id 2, NEW, 90000), (id 3, PAID, 40000), (id 4, PAID, 250000) ]`.

| Operation | What it does | Example | Result |
|---|---|---|---|
| `filter(p)` | keep elements where `p` is true | `.filter(o -> o.status() == PAID)` | orders 1, 3, 4 |
| `map(f)` | transform each element | `.map(Order::totalPaise)` | 250000, 40000, 250000 |
| `flatMap(f)` | map each element to a *stream*, then flatten | `orders.stream().flatMap(o -> o.items().stream())` | all items of all orders in one stream |
| `distinct()` | remove duplicates (uses `equals`) | `.distinct()` on the totals | 250000, 40000 |
| `sorted(cmp)` | sort | `.sorted(Comparator.comparingLong(Order::totalPaise))` | by total ascending |
| `limit(n)` / `skip(n)` | first n / drop n | `.skip(1).limit(2)` | middle slice |
| `peek(c)` | look at each element (debugging) | `.peek(System.out::println)` | same stream |
| `mapToLong(f)` | to a primitive stream (no boxing) | `.mapToLong(Order::totalPaise)` | `LongStream` |

Terminal examples:

```java
long n = orders.stream().filter(PAID).count();                          // 3
Optional<Order> big = orders.stream().max(comparingLong(Order::totalPaise));
boolean any = orders.stream().anyMatch(o -> o.totalPaise() > 200_000);  // true
List<Long> ids = orders.stream().map(Order::id).toList();               // unmodifiable list [1, 2, 3, 4]
String csv = orders.stream().map(o -> String.valueOf(o.id())).collect(Collectors.joining(","));   // "1,2,3,4"
long sum = orders.stream().mapToLong(Order::totalPaise).sum();          // 630000
```

### `flatMap`: the one people stumble on

`map` is one-to-one; `flatMap` is one-to-many followed by flattening:

```
orders:   [ order1(items a,b), order2(items c), order3(items d,e) ]

map(o -> o.items())          → Stream< List<Item> >   → [ [a,b], [c], [d,e] ]     (nested)
flatMap(o -> o.items().stream()) → Stream<Item>        → [ a, b, c, d, e ]          (flat)
```

Use `flatMap` when each element yields zero or more results (tags of posts, words of lines, children of nodes).

### `reduce`: the general fold

```java
int sum = Stream.of(1, 2, 3, 4).reduce(0, Integer::sum);          // ((((0+1)+2)+3)+4) = 10
Optional<Integer> max = Stream.of(3, 9, 4).reduce(Integer::max);   // Optional[9]
```

`reduce` combines elements two at a time using an associative operation, starting from an identity. Most common reductions already exist as named operations (`sum`, `max`, `count`, `joining`), so reach for `reduce` only for custom folds.

### Primitive streams

`IntStream`, `LongStream`, `DoubleStream` avoid boxing and have extras:

```java
IntStream.rangeClosed(1, 5).sum();              // 15
IntStream.range(0, names.size()).filter(i -> i % 2 == 0).mapToObj(names::get).toList();   // every second name
orders.stream().mapToLong(Order::totalPaise).summaryStatistics();   // count, sum, min, max, average in one pass
```

### Streams do not change the source

```java
List<Integer> raw = List.of(3, 1, 2);
List<Integer> sorted = raw.stream().sorted().toList();           // raw is untouched: [3, 1, 2]
```

A pipeline builds new results rather than editing the input, which is a big part of why it's easy to reason about.

### Reading the diagram

One box: `source (orders)`. **Everything begins at a source that merely *offers* elements; the following boxes in later steps will each be a stage the elements pass through.** Say which three parts every pipeline must have, and which of them is optional.

### What an interviewer will push on

*"What is a Stream and how does it differ from a Collection?"* "A collection stores data; a stream is a one-shot, lazy description of a computation over a source. It doesn't hold elements, can be consumed once, and doesn't modify the source."

*"Difference between `map` and `flatMap`?"* "`map` transforms each element into exactly one result; `flatMap` transforms each element into a stream of results and flattens them into one stream."

> **New words**
> - **Stream:** a one-shot, lazy pipeline over a data source.
> - **Source:** where a stream's elements come from.
> - **Intermediate operation:** a stage returning another stream.
> - **Terminal operation:** the final step that produces a result.
> - **`flatMap`:** map to streams and flatten.
> - **`reduce`:** combine elements into one value.
> - **Primitive stream:** `IntStream`, `LongStream`, `DoubleStream`.
> - **Declarative:** describing what you want, not how.

### Check yourself

**1. What happens if you call a terminal operation twice on the same stream?**
`IllegalStateException`: a stream can be consumed only once.

**2. Which operation turns `[[a,b],[c]]` into `[a,b,c]`?**
`flatMap`.

## 2
### Lazy: nothing until asked

The surprising property. The caption: *"Stages run only when the terminal operation pulls."* The picture adds `filter (paid)` and `map (total)`: `source → filter → map`.

### Building the pipeline does no work

```java
Stream<Long> pipeline = orders.stream()
        .filter(o -> { System.out.println("filter " + o.id()); return o.status() == PAID; })
        .map(o -> { System.out.println("map " + o.id()); return o.totalPaise(); });
// nothing printed yet! No element has been touched.

List<Long> result = pipeline.toList();         // NOW everything runs
```

Intermediate operations merely **record** stages. Only the terminal operation starts the flow, which means a stream with no terminal operation does nothing at all (a classic bug: `list.stream().peek(this::save);` saves nothing).

### One element at a time, through all stages

This is the part that surprises people. Elements do **not** pass stage by stage with everything done in each stage. Instead each element goes *all the way through* before the next one starts (**vertical processing**):

```java
Stream.of("a", "bb", "ccc")
      .filter(s -> { System.out.println("filter " + s); return s.length() > 1; })
      .map(s -> { System.out.println("map " + s); return s.toUpperCase(); })
      .forEach(s -> System.out.println("out " + s));
```

Output:

```
filter a        ← "a" fails the filter, never reaches map
filter bb
map bb
out BB
filter ccc
map ccc
out CCC
```

Not "filter a, filter bb, filter ccc, then map…". Consequences:

- **No intermediate collections** are created between stages: memory stays small, even for a billion elements
- A filter placed **early** saves work in every later stage, because rejected elements never reach them
- Order of operations matters for cost: `filter` before `map`, and `sorted` last (it must see everything, so it's a *barrier*)

### Short-circuiting

Some operations can stop early:

```java
Optional<Order> first = orders.stream().filter(o -> o.totalPaise() > 100_000).findFirst();
```

As soon as the first match is found, no more elements are read. With an infinite source this still terminates:

```java
Stream.iterate(1, x -> x * 2)             // 1, 2, 4, 8, ... infinite
      .filter(x -> x > 1000)
      .findFirst();                        // Optional[1024], after generating 11 elements
```

Short-circuiting operations: `limit`, `findFirst`, `findAny`, `anyMatch`, `allMatch`, `noneMatch`, `takeWhile`. A pipeline `Stream.iterate(...).sorted()` on an infinite source, however, never ends, because `sorted` can't emit anything until it has seen everything.

### Stateless versus stateful stages

| Kind | Operations | Needs |
|---|---|---|
| **Stateless** (each element independent) | `filter`, `map`, `flatMap`, `peek`, `mapToInt` | Nothing remembered: streams through |
| **Stateful** (needs other elements) | `sorted`, `distinct`, `limit`, `skip` | `sorted` buffers **all** elements; `distinct` keeps a set of seen ones; `limit`/`skip` keep a counter |

A stateful operation in the middle breaks the "one element at a time" flow: `sorted` has to collect everything before passing anything on. In a billion-element stream, a `sorted()` needs memory for a billion elements.

### The cost of laziness: debugging

Because nothing runs when you build the pipeline, a bug (an exception, a null) appears only at the terminal operation, and the stack trace is deep inside `ReferencePipeline` internals. Tips:

- Put `.peek(x -> log.debug("after filter: {}", x))` between stages to watch elements (remove it afterward; `peek` is for debugging, not logic)
- Break long pipelines into named intermediate variables or small helper methods
- Use the debugger's *Trace Current Stream Chain* feature (IntelliJ)
- Keep lambdas small and pure so failures point to one clear line

### Rules for lambdas inside pipelines

1. **Non-interfering:** don't modify the source while the pipeline runs (`list.stream().forEach(x -> list.add(...))` gives `ConcurrentModificationException`)
2. **Stateless:** don't depend on mutable outside state or the order of execution
3. **Side-effect-free** (prefer): avoid mutating captured variables

The anti-pattern:

```java
List<String> names = new ArrayList<>();
orders.stream().filter(PAID).forEach(o -> names.add(o.customer()));       // works sequentially, breaks under parallel (data race)
```

The right way is to let the stream produce the result:

```java
List<String> names = orders.stream().filter(PAID).map(Order::customer).toList();
```

### `peek`, `forEach` and `forEachOrdered`

- `forEach` is a terminal operation for **effects** (printing, sending); in a parallel stream the order is not defined
- `forEachOrdered` preserves the encounter order, at some cost in parallel
- `peek` is intermediate and, because it may be skipped when the terminal operation can compute the result without it (e.g. `count()` on a sized source), is unreliable for logic: *never* put business effects in `peek`

```java
List.of(1, 2, 3).stream().peek(System.out::println).count();       // Java 9+: prints NOTHING, count is computed from the size
```

### Characteristics and optimisation

Streams carry flags about their source (`SIZED`, `ORDERED`, `DISTINCT`, `SORTED`) that let the library skip work: `sorted()` on an already sorted `TreeSet` source is a no-op; `count()` on a sized source needn't traverse. This is possible *because* the pipeline is described first and executed later: the library sees the whole plan before running any of it, which a hand-written loop can't offer.

### Reading the diagram

Three boxes: `source (orders)`, `filter (paid)` and `map (total)`. **Arrows show the path one element takes: from the source, through the filter (where it may be dropped), then through the map; the next element only starts when the first is done.** Say what output you'd get from the earlier example if `filter` came *after* `map`.

### What an interviewer will push on

*"Are streams lazy? What does that mean?"* "Intermediate operations only describe stages; no element is processed until a terminal operation runs. Elements then flow one at a time through the whole pipeline, so no intermediate collections are built and short-circuiting operations such as `findFirst` can stop early."

*"Why is `peek` risky?"* "It's meant for debugging; the library may skip it if the result can be computed without visiting elements, for example `count()` on a sized source, and in parallel streams the order and thread are undefined, so business logic in it is unreliable."

> **New words**
> - **Lazy evaluation:** doing work only when the result is needed.
> - **Short-circuiting:** stopping before consuming everything.
> - **Stateful operation:** one needing to remember other elements.
> - **Barrier:** a stage that must see all input first (`sorted`).
> - **Encounter order:** the order elements appear in the source.
> - **Non-interfering:** the source isn't changed during the pipeline.
> - **Infinite stream:** a source with no end, such as `Stream.iterate`.

### Check yourself

**1. What does a pipeline with no terminal operation do?**
Nothing: no element is processed.

**2. Why put `filter` before `sorted`?**
Fewer elements reach the expensive, buffering `sorted` stage.

## 3
### Limits: not always clearer

Streams are a tool, not a religion. The caption: *"Index arithmetic and early exits with state often read better as loops."* The picture's last box: `sum (terminal)`, a good fit; this step covers where the fit is poor.

### Where streams shine

Pipelines are best at **shape-preserving data transformation**: filter, map, group, total. The fit is excellent when:

- Each element is processed **independently** of the others
- The steps are a **linear chain** of filter / map / aggregate
- The result is a **value** (a list, a total, a map), not a side effect
- You want to **parallelise** safely later

```java
Map<String, Long> ordersPerCity = orders.stream()
        .filter(o -> o.status() == Status.PAID)
        .collect(Collectors.groupingBy(Order::city, Collectors.counting()));
```

Five lines of clear intent; the loop equivalent needs a map, `getOrDefault` and an increment.

### Where loops read better

**1. Index arithmetic.** Comparing each element with its neighbour:

```java
// Loop: obvious
for (int i = 1; i < prices.length; i++) {
    if (prices[i] > prices[i - 1]) rises++;
}
// Stream: contortions
long rises = IntStream.range(1, prices.length).filter(i -> prices[i] > prices[i - 1]).count();
```

The stream version works, but the loop says it directly. Sliding windows, two-pointer algorithms and anything that needs `i + 1` or `i - 1` favour loops.

**2. Early exit with state.** Stop when a running condition is met, carrying state along:

```java
// Loop: find the first day the cumulative spend exceeds budget
long spent = 0;
for (int day = 0; day < spends.length; day++) {
    spent += spends[day];
    if (spent > budget) return day;
}
return -1;
```

A stream would need mutable state captured by a lambda (unsafe in parallel, unclear in sequence) or a custom collector. Java 9's `takeWhile`/`dropWhile` handle simple prefix conditions, but not "cumulative so far".

**3. Checked exceptions.** Lambdas can't throw them:

```java
for (Path p : paths) { Files.copy(p, target.resolve(p.getFileName())); }          // clean loop
paths.forEach(p -> { try { Files.copy(...); } catch (IOException e) { throw new UncheckedIOException(e); } });  // noisy
```

**4. Modifying several results or multiple outputs at once.** A loop that updates three counters in one pass is natural; a stream needs several passes or a custom collector (`Collectors.teeing` handles two).

**5. Complex branching and local variables.** Many `if/else` branches, `continue`, `break`, and reuse of intermediate values are straightforward in a loop and awkward as chained lambdas.

**6. Debugging and stepping.** Breakpoints inside lambdas inside pipelines are harder to use than breakpoints in a loop body.

**7. Performance-critical inner loops.** For small collections and simple arithmetic, a plain loop avoids the pipeline setup (several objects allocated per stream) and lambda calls. The JIT often inlines streams well in hot code, but for a tight inner loop over a primitive array, a `for` loop is at least as fast and sometimes 2–5× faster. Measure with JMH before deciding either way; for code that runs rarely, readability matters far more than nanoseconds.

### A readable-stream checklist

A pipeline reads well when:

- Each stage is **one short expression** (or a method reference)
- It has **≤ ~5 stages**; longer chains are split into named steps
- Stages are **named** where complicated: extract `isEligible(o)` rather than a 4-line lambda
- Lambdas are **side-effect-free**
- The type flow is obvious (not 3 nested `flatMap`s and a custom collector)

Compare:

```java
// hard to read
orders.stream().filter(o -> o.items().stream().anyMatch(i -> i.category().equals("book") && i.qty() > 2 && !i.returned()) && o.customer().tier() != Tier.NEW).map(...)...

// easier
orders.stream()
      .filter(this::hasBulkBooks)
      .filter(this::isEstablishedCustomer)
      .map(OrderSummary::of)
      .toList();
```

### `Collectors.teeing` and friends: when you need two answers

```java
record Range(long min, long max) {}
Range r = prices.stream().collect(Collectors.teeing(
        Collectors.minBy(naturalOrder()), Collectors.maxBy(naturalOrder()),
        (mn, mx) -> new Range(mn.get(), mx.get())));         // two aggregates in one pass
```

For something like this, a loop with two variables is arguably clearer. Choose the tool that reads best.

### Common mistakes

| Mistake | Fix |
|---|---|
| Reusing a stream | Create a new stream from the source each time |
| Forgetting the terminal operation | Nothing runs: always end with one |
| `forEach` building a list (mutating outside state) | Use `collect` or `toList()` |
| Using `parallel()` by default | Measure; most pipelines on small data are slower in parallel (next lesson) |
| `list.stream().forEach(...)` | `list.forEach(...)` is the same and shorter |
| `stream().collect(toList())` then mutating the result | `Collectors.toList()` returns a mutable list, but `Stream.toList()` (Java 16+) returns an **unmodifiable** one: choose deliberately |
| Boxing in long numeric pipelines | Use `mapToInt`/`mapToLong` |
| `sorted()` on an infinite stream | Never finishes |
| Big streams of `Optional`s | `flatMap(Optional::stream)` (Java 9+) removes empties |
| Stream for a single element | Plain code is clearer |

### Streams versus databases

If the data lives in a database, filtering and aggregating **in SQL** is nearly always better than loading rows and streaming over them in Java: indexes, set-based execution and less data over the network. Streams are for in-memory data that is already where you need it.

```sql
SELECT city, COUNT(*) FROM orders WHERE status = 'PAID' GROUP BY city;      -- one query, a few rows returned
```

### The whole answer, in one minute

> "A stream is a lazy, one-shot pipeline: a source, any number of intermediate stages such as filter, map and flatMap, and exactly one terminal operation that triggers the work. Elements flow through all stages one at a time, with no intermediate collections, and short-circuiting operations like `findFirst` can stop early; nothing at all happens without a terminal operation. Stateful stages like `sorted` and `distinct` must buffer, so I filter first. I keep lambdas pure and non-interfering and let the stream produce the result rather than mutate outside state. Streams are great for filter-map-aggregate; for index arithmetic, early exits with running state, checked exceptions or hot inner loops, a plain loop is clearer or faster, and for data in a database I let SQL do the filtering."

### Reading the diagram

Four boxes: `source (orders)`, `filter (paid)`, `map (total)` and `sum (terminal)`. **The first three describe the work; only the last box makes anything happen, and it also ends the stream: nothing more can be chained after it.** Say which kind of task from this step you would write as a loop even though a stream could do it.

### What an interviewer will push on

*"When would you not use a stream?"* "When the logic needs index arithmetic or neighbours, early exit based on running state, checked exceptions, several outputs from one pass, or complex branching, because a loop is clearer there; also in measured hot inner loops, and when a database query could do the filtering."

*"Why not mutate a list from inside `forEach`?"* "It relies on side effects and ordering, so it's fragile and unsafe under parallel execution. Using `collect` or `toList` lets the stream own the result, which is correct sequentially and in parallel."

> **New words**
> - **Pipeline:** a source, stages and a terminal operation.
> - **Vertical processing:** each element goes through all stages before the next starts.
> - **`takeWhile` / `dropWhile`:** take or skip a prefix while a condition holds.
> - **`Collectors.teeing`:** feed two collectors from one pass and combine.
> - **JMH:** the Java Microbenchmark Harness.
> - **Two-pointer / sliding window:** algorithms needing index positions.
> - **Unmodifiable:** can't be changed through this reference.

### Check yourself

**1. Name two situations where a loop is clearer than a stream.**
For example comparing neighbouring elements by index, or exiting early based on a running total.

**2. Why is `Stream.toList()` different from `Collectors.toList()`?**
`Stream.toList()` returns an unmodifiable list; `Collectors.toList()` returns a mutable `ArrayList`.
