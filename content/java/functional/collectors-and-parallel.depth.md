## Going deeper

`groupingBy` takes a downstream collector: `counting`, `summingLong`, `mapping`, `toList`. `toMap` throws on duplicate keys unless given a merge function, and fails on null values. Choose the map type with the supplier argument when order matters: `groupingBy(f, TreeMap::new, counting())`. `teeing` computes two results in one pass. `Stream.toList()` returns an unmodifiable list, while `Collectors.toList()` promises nothing about mutability.

## Harder questions, answered

**Why did grouping throw `NullPointerException`?** The classifier returned null, which `groupingBy` does not allow. Map it to a named bucket.

**When should the database do the grouping?** Almost always when the data lives there: fetching a million rows to count them in Java wastes network and heap.
