## Going deeper

`ArrayList` is almost always the right list: contiguous references and fast iteration. `LinkedList` rarely wins, despite its theoretical constant-time insertion, because reaching the position is linear and nodes scatter in memory. `LinkedHashMap` keeps insertion or access order, enough for a simple least-recently-used cache. `TreeMap` gives sorted order and range queries. `List.of` and `Map.of` are immutable and reject nulls, and `Arrays.asList` is a fixed-size view of the array.

## Harder questions, answered

**Why did `list.remove(1)` remove the wrong thing?** For a `List<Integer>` it removes the element at index 1; use `Integer.valueOf(1)` to remove the value.

**What is fail-fast iteration?** A best-effort check that throws if the collection changes during iteration. It is a bug detector, not a thread-safety guarantee.
