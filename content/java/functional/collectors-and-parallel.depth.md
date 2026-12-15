## Going deeper

`groupingBy` takes a downstream collector: `counting`, `summingLong`, `mapping`, `toList`. `toMap` throws on duplicate keys unless given a merge function, and fails on null values. Choose the map type with the supplier argument when order matters: `groupingBy(f, TreeMap::new, counting())`. `teeing` computes two results in one pass. `Stream.toList()` returns an unmodifiable list, while `Collectors.toList()` promises nothing about mutability.

## Harder questions, answered

**Why did grouping throw `NullPointerException`?** The classifier returned null, which `groupingBy` does not allow. Map it to a named bucket.

**When should the database do the grouping?** Almost always when the data lives there: fetching a million rows to count them in Java wastes network and heap.

## A worked example

```java
record Order(String city, String status, long cents) {}

Map<String, Long> paidByCity = orders.stream()
        .filter(o -> o.status().equals("PAID"))
        .collect(groupingBy(Order::city, TreeMap::new, summingLong(Order::cents)));
```

The filter keeps paid orders, `groupingBy` chooses the key, `TreeMap::new` keeps cities sorted and `summingLong` reduces each group to one number without building intermediate lists. To get the orders themselves, use `toList()` as the downstream collector. `partitioningBy` is the two-group special case and always returns both `true` and `false` keys.

For duplicates, `toMap(Order::city, Order::cents)` throws on the second order in a city. Adding `Long::sum` as a third argument says how to combine them.

## Common mistakes

- Adding to an outside `ArrayList` from a parallel `forEach`, which loses elements.
- Using `reduce` with a mutable object. Use `collect`, which gives each thread its own container.
- Parallelising a tiny list, where the overhead exceeds the work.
- Parallel over a `LinkedList` or an I/O source, which splits badly.
- Expecting `forEach` to keep order in parallel. `forEachOrdered` does, and gives up some of the gain.

## What interviewers probe

You will be asked when parallel streams help. A good answer weighs the number of elements times the cost of each, whether the source splits evenly, whether the work is independent, and whether the common pool is shared with other users. For I/O, say you would use an executor or virtual threads with a clear limit, not a parallel stream. Then say you would measure both versions with realistic data.

## Check yourself

**What must be true of the combiner and accumulator?** The operation has to be associative, so that splitting the data in any way gives the same result. Subtraction is not, and a parallel reduce with it returns different answers on different runs.

## Practice

Given a list of orders, produce in turn: the total per city, the largest order per city with `maxBy`, a comma-separated list of IDs per status with `mapping` and `joining`, and both a count and a sum per customer with `teeing` or `summarizingLong`. Write each as a loop too, and say which you would keep in a code review.

Then take a CPU-heavy function, such as hashing many strings, and time sequential against parallel at 100, 10,000 and 1,000,000 elements. Note where parallel starts to win on your machine, and that the answer changes when other work is using the cores. That measurement is a better interview answer than any rule of thumb.

Remember that grouping holds all groups in memory, so for unbounded input do the aggregation in the database or a stream processor.

## In one minute

Collectors describe how to fold a stream into a result, and they compose: group by a key, then count, sum or list within each group. Parallel streams share one pool and pay off only for large, independent, CPU-bound work, which you should confirm by measuring.

Order of results also follows the source unless the collector says otherwise.
