---
title: Packing the school bag
level: intermediate
minutes: 11
summary: "Books in the big compartment, pens in the front, lunch on the side, and count at the end. Collectors sort a stream into compartments. Plus: why calling in helpers for one school bag isn't worth it."
outcomes:
  - Group, count and sum with collectors
  - Nest collectors
  - Avoid the trap in toMap
  - Judge when parallel streams pay off
key_points:
  - groupingBy makes compartments. The second collector says what happens within them.
  - toMap throws with duplicate keys unless you give a rule.
  - Parallel is only for a lot of pure computing.
  - Parallel streams share one pool with the whole program.
references:
  - {kind: docs, title: "Collectors", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/stream/Collectors.html", source: Oracle, minutes: 12, why: "All of them, each with a small example."}
  - {kind: docs, title: "The Stream API", url: "https://dev.java/learn/api/streams/", source: dev.java, minutes: 40, why: "Among other things chapters on collectors and on parallel streams."}
  - {kind: docs, title: "Package java.util.stream", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/stream/package-summary.html", source: Oracle, minutes: 12, why: "What applies in parallel: no state, no interference, an associative reduction."}
interview:
  - q: When do you use parallelStream?
    level: intermediate
    a: "Rarely. It needs a lot of elements, pure computing per element, and a source that can be split well, such as an array or ArrayList. In a web server hardly ever, there the cores are already busy with other requests, and all parallel streams share the common ForkJoinPool. A blocking call in it slows down everything else. For IO I use virtual threads. And I measure before and after."
  - q: How do you count orders per city with streams?
    level: beginner
    a: "collect with groupingBy(Order::city, counting()). The first argument determines the compartment, the second is a downstream collector, which says what's to become of the elements in a compartment. Instead of counting it could be summingLong, mapping to a set, or another groupingBy. If the order matters, I give a TreeMap as the map supplier."
---
In the evening the school bag's packed. **Books** in the big compartment, **pens** in the front, **lunch** on the side. For each thing you ask: *which compartment?* And with the pens it's enough to know *how many*.

## Two questions, two parameters

Two questions, two parameters:

```java
import java.util.stream.*;
record Item(String kind, String name, int grams) {}
var bag = List.of(new Item("book", "Maths", 600), new Item("pen", "blue", 10),
                  new Item("book", "Hindi", 400), new Item("pen", "red", 12), new Item("food", "roti", 250));

bag.stream().collect(Collectors.groupingBy(Item::kind, TreeMap::new, Collectors.counting()))
// {book=2, food=1, pen=2}
```

- `Item::kind`: which compartment?
- `counting()`: what happens inside it?
- `TreeMap::new` in the middle is optional, and gives sorted compartments.

:::slides
title: groupingBy at work
frames:
  - title: "Maths comes"
    text: "Compartment \"book\" doesn't exist yet, so it's created."
    viz:
      - {type: map, title: result, entries: [[book, "1"]], tones: {book: found}}
  - title: "blue, Hindi, red"
    text: "Each to its own compartment, in one pass."
    viz:
      - {type: map, title: result, entries: [[book, "2"], [pen, "2"]], tones: {book: active, pen: active}}
  - title: "With a different second collector"
    text: "`summingInt(Item::grams)`: the same compartments, now weight instead of number."
    viz:
      - {type: map, title: result, entries: [[book, "1000"], [pen, "22"], [food, "250"]], tones: {book: blue, pen: blue, food: blue}}
:::

:::cards
title: What can go into the compartments?
items:
  - {front: "nothing given", back: "A list of the elements."}
  - {front: "`counting()`, `summingLong(…)`, `averagingInt(…)`", back: "A number."}
  - {front: "`mapping(Item::name, toSet())`", back: "Transform first, then collect."}
  - {front: "`maxBy(comparator)`", back: "The largest per compartment (as an `Optional`)."}
  - {front: "`groupingBy(…)` once more", back: "Compartments within compartments: city → month → number."}
:::

```java
bag.stream().collect(Collectors.groupingBy(Item::kind, TreeMap::new,
    Collectors.mapping(Item::name, Collectors.joining("+"))))        // {book=Maths+Hindi, food=roti, pen=blue+red}

bag.stream().collect(Collectors.partitioningBy(i -> i.grams() > 300, Collectors.counting()))   // {false=3, true=2}

bag.stream().collect(Collectors.summarizingInt(Item::grams)).getMax()                          // 600
```

If you know SQL: that's `GROUP BY`. And if the data's in the database, do it **there**, instead of fetching a million rows to count them.

## toMap, and its trap

```java
bag.stream().collect(Collectors.toMap(Item::kind, Item::name))       // IllegalStateException: Duplicate key book …
bag.stream().collect(Collectors.toMap(Item::kind, Item::name, (a, b) -> a, TreeMap::new))   // {book=Maths, food=roti, pen=blue}
```

Two books, one key. Java refuses to guess. The third parameter's the rule: the first wins.

:::quiz
questions:
  - q: "Your test with three customers is green. In operation, `toMap(Customer::email, …)` throws \"Duplicate key\". What's the best reaction?"
    options: ["(a, b) -> a, and done", "Swallow the exception", "Ask first: may an email exist twice? If not, there's an error in the data, and the exception was right", "Use a list"]
    answer: 3
    why: "The rule `(a, b) -> a` silently makes one customer disappear. Sometimes right, but it should be a decision."
  - q: "`groupingBy(Order::city)`, and one order has city = null. What happens?"
    options: ["NullPointerException", "A compartment null", "It's skipped", "An empty string"]
    answer: 1
    why: "groupingBy doesn't accept null keys. Filter beforehand, or replace by \"unknown\"."
:::

## Call in helpers?

`.parallel()` or `parallelStream()`: the amount's divided, several cores work, the results are put together. Sounds free of charge. It isn't.

For **one** school bag, you ring up eight friends, distribute the pencils, and in the end put eight half-packed bags together. You'd have been quicker alone. For 10,000 bags it looks different.

:::compare
title: When does it pay off?
tabs:
  - label: "Yes"
    text: |
      - 100,000 elements or more, **and** real computing for each
      - the source can be split: array, `ArrayList`, `IntStream.range`
      - no order necessary
      - the cores are otherwise idle (a nightly calculation, a desktop program)
  - label: "No"
    text: |
      - small amounts
      - web server: the cores are already busy with other requests
      - `LinkedList`, `Stream.iterate`, reading from files: hard to split
      - network or database calls inside
:::

:::note
kind: warning
title: One pool for everybody
text: "All parallel streams in the entire program share **one** pool with roughly as many threads as cores. If eight of them wait for a slow web page, then every other parallel stream in the program waits too, even in a library you know nothing about. For waiting (network, files), virtual threads are the right tool."
:::

:::order
prompt: "Something's to run in parallel. How do you proceed?"
items:
  - "Measure where the time goes"
  - "Is it computing or waiting?"
  - "Computing, and a lot of it: try `.parallel()`"
  - "Is the result the same?"
  - "Measure again, on the machine where it'll run"
  - "Not clearly faster? Take it out again"
why: "\"Is the result the same?\" sounds silly. But a reduction such as `(a, b) -> a - b` gives something different in parallel each time, because it isn't associative."
:::

:::sort
prompt: "Safe in parallel?"
buckets: [Safe, Dangerous]
items:
  - {text: "`.mapToLong(x -> x * x).sum()`", into: Safe, why: "Pure, and adding is associative."}
  - {text: "`.forEach(x -> list.add(x))`", into: Dangerous, why: "ArrayList and several threads: elements get lost."}
  - {text: "`.collect(Collectors.toList())`", into: Safe, why: "Each helper gets a bag of their own, they're put together at the end."}
  - {text: "`.reduce(10, Integer::sum)`", into: Dangerous, why: "10 isn't a neutral start value: each part starts with 10. With 8 parts, 80 comes in."}
:::

:::video
youtube_id: PMhrMDHFFW4
title: "Java 8 GroupingBy Example | Collectors.groupingBy"
channel: Code Decode
minutes: 16
why: "Goes from simple grouping to nested, with typical interview tasks."
:::

:::think
prompt: |
  A monthly report: for each city, turnover, number of orders and the best customer. Somebody has written three streams over the same 2 million orders, each with its own database query, all with `parallelStream()`. It takes 40 seconds. What do you look at first?
answer: |
  Not at the `parallel`. At the **transport**: 2 million orders are fetched, three times. That's where nearly all the time goes.

  1. **Do it in the database.** Turnover and number per city are one line of SQL:

     `SELECT city, SUM(amount), COUNT(*) FROM orders WHERE … GROUP BY city`

     The best customer is a second one with a window function. A few dozen rows come back instead of 2 million.

  2. If it really has to be in Java (data from a file, or complex rules): fetch **once**, and do everything in one pass. For two results at once there's `Collectors.teeing`:

     ```java
     record Sum(long total, long count) {}
     Stream.of(500L, 200L).collect(Collectors.teeing(
         Collectors.summingLong(x -> x), Collectors.counting(), Sum::new))     // Sum[total=700, count=2]
     ```

  3. `parallelStream` then comes last. Adding up 2 million numbers takes a few milliseconds on one core. There's nothing left to share out.

  The pattern repeats itself: whoever starts with threads speeds up the part that was already fast. First ask **what** is being done, then how often, and only then with how many hands.
:::
