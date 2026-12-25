---
title: The assembly line at the dosa stall
level: intermediate
minutes: 11
summary: "Pour batter, fill, fold, serve. Each station does one thing, and nothing moves until somebody orders. Streams work the same way, and the second half of that sentence explains most surprises."
outcomes:
  - Formulate transformations as a stream
  - Explain laziness and its consequences
  - Avoid side effects
  - Decide between a stream and a loop
key_points:
  - Source, stations, one end. Without an end nothing happens.
  - Elements pass through one by one, not station by station.
  - A stream can be used only once.
  - Stations shouldn't change anything outside.
  - A loop is fine too.
references:
  - {kind: docs, title: "The Stream API", url: "https://dev.java/learn/api/streams/", source: dev.java, minutes: 40, why: "Several chapters, from map-filter-reduce to flatMap and collectors."}
  - {kind: docs, title: "Package java.util.stream", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/stream/package-summary.html", source: Oracle, minutes: 12, why: "The official rules: laziness, no interference, no state, order."}
  - {kind: docs, title: "JEP 485: Stream Gatherers", url: "https://openjdk.org/jeps/485", source: OpenJDK, minutes: 10, why: "Since Java 24: stations of your own, for example windows of three elements."}
interview:
  - q: What does it mean that streams are lazy?
    level: intermediate
    a: "The intermediate operations only describe what's to be done. Only the terminal operation starts it, and then pulls element by element through the whole chain. So findFirst stops as soon as it has something, and infinite sources are possible with limit. The consequence is that a peek or map without a terminal operation does nothing at all. sorted is an exception in the middle, it has to see all elements first."
  - q: When do you prefer a loop?
    level: intermediate
    a: "When I need checked exceptions, break off in the middle with logic, update several results at once, or look at neighbours. And if the stream becomes a puzzle. Speed is rarely the argument, with small amounts in a hot spot a loop is somewhat faster."
---
A dosa stall at lunchtime. Station 1 pours batter, station 2 fills, station 3 folds, at the end it's served. Each does **one** thing.

And: if nobody orders, all stand still. The cook doesn't pour a hundred dosas in stock. One is pulled through, right to the end, then the next.

```java
record Order(String city, long amount, boolean paid) {}
var orders = List.of(new Order("Pune", 500, true), new Order("Goa", 90, false),
                     new Order("Pune", 200, true), new Order("Delhi", 700, true));

orders.stream()                              // source
    .filter(Order::paid)                     // station: only paid ones
    .filter(o -> o.amount() >= 300)          // station: only large ones
    .map(Order::city)                        // station: turn into a city
    .toList()                                // end                  [Pune, Delhi]
```

It reads like the task: "Of the paid ones over 300, the cities."

:::slides
title: One by one, not station by station
nodes:
  s: dataset 0,1.4 Orders
  f: worker 4,1.4 filter | paid?
  m: worker 8,1.4 map | city
  e: user 12,1.4 findFirst
frames:
  - title: "Nothing's happening yet"
    text: "`filter` and `map` only write down what should be done."
    hot: [s]
  - title: "The end pulls"
    text: "`findFirst()` asks for **one**. The first order goes through all the stations."
    links: ["s ~> f: Pune", "f ~> m", "m ~> e: \"Pune\""]
    hot: [e]
  - title: "Done"
    text: "It's enough. The other three orders were never touched."
    links: ["s -> f", "f -> m", "m -> e"]
    hot: [e]
:::

You can watch it:

```java
Stream.of("a", "b", "c")
    .peek(x -> System.out.print("look:" + x + " "))
    .filter(x -> !x.equals("a"))
    .findFirst()                             // look:a look:b  → Optional[b]
```

"c" never shows up. That's also why a stream can have an endless source, as long as something further back says "enough":

```java
Stream.iterate(1, x -> x * 2).limit(8).toList()        // [1, 2, 4, 8, 16, 32, 64, 128]
```

One station's an exception: `sorted` has to see **all** the elements before it can let the first one through. So never `sorted` on an endless source.

:::quiz
questions:
  - q: "`orders.stream().map(o -> { save(o); return o; });`. How many are saved?"
    options: ["All", "None: there's no end, so nothing runs", "The first", "Error"]
    answer: 2
    why: "The most common stream mistake. If you want to do something with each, take a `for` loop, or `forEach`."
  - q: "`var s = orders.stream(); s.count(); s.toList();`"
    options: ["Works", "An empty list", "IllegalStateException: a stream can be used only once", "Double the list"]
    answer: 3
    why: "The belt has run through. Take a new one from the source: `orders.stream()`."
:::

## The stations

:::cards
title: What you use all the time
items:
  - {front: "`filter`", back: "Lets through what fits."}
  - {front: "`map`", back: "Turns one into another. `mapToInt`, `mapToLong` for numbers, they've got `sum()` and `average()`."}
  - {front: "`flatMap`", back: "Each delivers several: from orders to all their items, as **one** stream."}
  - {front: "`distinct`, `sorted`", back: "Without duplicates, sorted. Both have to remember things."}
  - {front: "`limit`, `takeWhile`", back: "Only the first n, or as long as something's true."}
  - {front: "`anyMatch`, `noneMatch`", back: "Ends that stop as soon as the answer's certain."}
:::

```java
List.of(List.of("tea", "rice"), List.of("dal")).stream().flatMap(List::stream).toList()   // [tea, rice, dal]
orders.stream().mapToLong(Order::amount).sum()                                            // 1490
IntStream.rangeClosed(1, 5).mapToObj(i -> i * i).toList()                                 // [1, 4, 9, 16, 25]
```

## Don't reach outside

:::compare
title: Collecting
tabs:
  - label: Like this
    text: |
      ```java
      var cities = orders.stream().map(Order::city).distinct().toList();
      ```
      What goes in comes out at the other end.
  - label: Not like this
    text: |
      ```java
      var bad = new ArrayList<String>();
      orders.stream().forEach(o -> bad.add(o.city()));
      ```
      A station that throws things out of the window into somebody else's box. In parallel, elements get lost. And the reader has to look for the result somewhere else.
:::

## Stream or loop?

:::sort
prompt: What's clearer?
buckets: [Stream, Loop]
items:
  - {text: "Filter, transform, collect", into: Stream, why: "Made for it."}
  - {text: "Compare each element with the previous one", into: Loop, why: "Streams don't know their neighbours. (Since Java 24: `Gatherers.windowSliding(2)`.)"}
  - {text: "Read files, with IOException", into: Loop, why: "Checked exceptions and lambdas don't like each other."}
  - {text: "Does at least one fit?", into: Stream, why: "`anyMatch`"}
  - {text: "Send each order and count successes and errors", into: Loop, why: "It's about the effect, not about a transformation."}
:::

For a small list in very hot code, a loop is somewhat faster. In 99% of cases you won't measure a difference beside one database query.

:::note
kind: warning
title: toList() can't be changed
text: "`stream.toList()` (since Java 16) returns an unmodifiable list. `collect(Collectors.toList())` usually returns an ArrayList, but that isn't promised. If you want to go on adding: `collect(Collectors.toCollection(ArrayList::new))`."
:::

:::order
prompt: "The order of the stations makes a difference. What's cheapest?"
items:
  - "`filter`: throw out first what isn't needed"
  - "`map`: transform only the rest"
  - "`sorted`: sort only what remains"
  - "`limit`: take the first ten"
why: "`sorted` before `filter` gives the same result, but sorts a million instead of a hundred. And if the source is a database: filter **there**."
:::

:::video
youtube_id: tklkyVa7KZo
title: "Stream API in Java"
channel: Telusko
minutes: 26
why: "Writes filter, map and reduce first as a loop, then as a stream."
:::

:::think
prompt: |
  A colleague's proud of this chain of 14 stations with nested ternaries and a `reduce` that builds a map. It's correct. In the review you spend ten minutes understanding it. What do you say?
answer: |
  First something true: it's correct, and there are tests. Then the matter itself: *I needed ten minutes for it, and in six months both of us will need ten minutes.*

  What usually helps, in this order:

  1. **Give names to the lambdas.** `.filter(this::isDueForReminder)` instead of three conditions with `&&`. Often that alone is enough.
  2. **Split it in two.** An intermediate result with a good name: `var overdue = …toList();`, and then go on. That costs one small list and gives the reader a place to breathe. And the debugger too.
  3. **Take the right end.** A `reduce` that builds a map is a `Collectors.groupingBy` that somebody hasn't found yet.
  4. **Or a loop.** If it updates several things at once, eight honest lines are better than one clever expression.

  A rule of thumb: you should be able to **read out** a chain. "From the open orders, the overdue ones, by customer." Where you get stuck when reading aloud, something's missing: a name or a line break.

  Streams were introduced so that code says *what* and not *how*. If it says neither any more, it's lost its purpose.
:::
