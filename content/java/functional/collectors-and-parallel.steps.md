## 1
A collector has a supplier for the empty container, an accumulator that adds one element, and a combiner that joins two containers when work was split. `Collectors.toList()` and `joining(", ")` are built this way. `toMap` throws on duplicate keys unless you pass a merge function, a frequent surprise in production.

## 2
`orders.stream().collect(groupingBy(Order::city, counting()))` returns a map from city to number of orders in a single pass, instead of a loop with `if (!map.containsKey(...))`. Swap `counting()` for `summingLong(Order::cents)` or `mapping(Order::id, toList())`. Use a `TreeMap::new` factory when the output must be ordered.

## 3
`parallel()` splits the source and runs on the common fork-join pool, which all parallel streams in the process share. It helps with large, CPU-bound, independent work over data that splits well, such as arrays. A blocking call inside one can stall unrelated parts of the application. Measure before keeping it.
