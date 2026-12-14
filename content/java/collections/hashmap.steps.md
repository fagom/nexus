## 1
For `map.put("apple", 3)`, the JVM calls `"apple".hashCode()`, XORs the high 16 bits into the low ones, and takes `hash & (n - 1)` as the index, where n is the table size. n is always a power of two, so the mask replaces a slower division. Mixing matters because only low bits are used.

## 2
If two keys pick bucket 5, the second is linked to the first, and a lookup calls `equals` along the chain. With a decent hash, chains hold one or two entries. When one reaches eight and the table has at least 64 slots, it becomes a red-black tree, so a bad or hostile hash costs O(log n), not O(n).

## 3
The default load factor is 0.75, so a table of 16 resizes on the thirteenth entry, to 32. Every entry is moved, a one-off O(n) cost that may show as a latency spike with millions of entries. `HashMap.newHashMap(1000)` sizes it for a thousand entries up front.
