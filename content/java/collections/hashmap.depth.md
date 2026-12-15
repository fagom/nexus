## Going deeper

A `HashMap` is an array of buckets whose size is a power of two. The hash is spread by mixing high bits into low ones, then masked to pick a bucket. Collisions chain, and a long chain in a large table becomes a balanced tree, which limits the damage of bad or hostile hashes. Past the load factor (0.75 by default) the table doubles and entries are redistributed, a pause proportional to size. Presizing with `HashMap.newHashMap(n)` (Java 19) avoids repeated resizing.

## Harder questions, answered

**What happens if two threads write without synchronisation?** Lost entries, wrong size and, historically, endless loops during resize. Use `ConcurrentHashMap`.

**Why must keys be effectively immutable?** The bucket is chosen at insertion; a changed hash looks elsewhere.

## A worked example

Counting words shows the idioms that matter:

```java
Map<String, Integer> counts = HashMap.newHashMap(words.size());
for (String w : words) counts.merge(w, 1, Integer::sum);
```

`merge` inserts 1 the first time and adds afterwards, with one hash computation instead of a `get` followed by a `put`. For grouping, `computeIfAbsent(key, k -> new ArrayList<>()).add(value)` creates the list only when needed.

With a table of 16, a key whose spread hash is `0x1234` lands in bucket 4, since the mask is 15. After doubling to 32 the mask is 31 and the same key goes to bucket 20. Each entry either stays or moves by exactly the old capacity, which is why resizing can split chains cheaply.

## Common mistakes

- A key whose `hashCode` depends on a mutable field.
- Overriding `equals` but not `hashCode`.
- Relying on iteration order, which changes with size and Java version.
- Removing entries while looping over `keySet`. Use `removeIf`.
- Sharing one instance between writing threads.

## What interviewers probe

This is one of the most asked Java questions. Walk through `put`: hash, spread, mask, compare along the chain, replace or append, then resize if past the threshold. Then expect: why powers of two, why treeify at eight, what `null` keys do (they go to bucket 0), and how `ConcurrentHashMap` differs. That class locks single buckets for writes, lets reads proceed without locks and forbids nulls, because a null result would be ambiguous between “absent” and “present”.

## Practice

Build a tiny hash map yourself with an array of linked lists, `put`, `get` and resizing at a load factor of 0.75. It takes about forty lines and makes every interview question concrete. Then give it a key class whose `hashCode` returns 1 and time a hundred thousand insertions against a proper hash.

Explain what you observe: the constant hash turns each operation into a walk of one chain. The real `HashMap` limits the damage with trees, but only when the keys can be ordered, and still pays more per step.

For sizing, remember that the constructor `new HashMap<>(1000)` sets the table capacity, not the number of entries it can hold without resizing, which is why `HashMap.newHashMap(1000)` exists. This small difference is a good detail to mention when performance comes up.

## In one minute

Hash, spread, mask to a bucket, compare along the chain. The table doubles past the load factor, long chains become trees, keys must not change and it is not safe for concurrent writes.
