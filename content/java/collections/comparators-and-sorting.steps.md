## 1
`compare(a, b)` returns a negative number if `a` comes first, zero if they tie and positive if `b` comes first. Write `Comparator.comparing(Person::age)` rather than `a.age() - b.age()`, since subtraction overflows for large values of opposite sign and silently reverses the order.

## 2
`comparing(Person::city).thenComparing(Person::name).thenComparingLong(Person::id)` orders by city, then name, then a unique ID. Without a final unique key, two equal people can appear in either order between runs, which breaks pagination: a row may show on two pages or on none. Use `reversed()` with care, since it flips the whole chain before it.

## 3
Sorting a million items to show ten does about 20 million comparisons. A heap of size ten needs roughly one comparison for most items. If the data is in a database, `ORDER BY score DESC LIMIT 10` with an index reads only ten rows, without ever loading the rest into your process.
