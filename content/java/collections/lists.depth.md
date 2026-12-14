## Going deeper

`ArrayList` is almost always the right list: contiguous references and fast iteration. `LinkedList` rarely wins, despite its theoretical constant-time insertion, because reaching the position is linear and nodes scatter in memory. `LinkedHashMap` keeps insertion or access order, enough for a simple least-recently-used cache. `TreeMap` gives sorted order and range queries. `List.of` and `Map.of` are immutable and reject nulls, and `Arrays.asList` is a fixed-size view of the array.

## Harder questions, answered

**Why did `list.remove(1)` remove the wrong thing?** For a `List<Integer>` it removes the element at index 1; use `Integer.valueOf(1)` to remove the value.

**What is fail-fast iteration?** A best-effort check that throws if the collection changes during iteration. It is a bug detector, not a thread-safety guarantee.

## A worked example

Removing every even number looks easy and often goes wrong:

```java
for (int i = 0; i < list.size(); i++)
    if (list.get(i) % 2 == 0) list.remove(i);   // skips elements

list.removeIf(x -> x % 2 == 0);                  // correct
```

After removing index i, the next element slides into i and the loop steps past it. It also costs O(n²), since each removal shifts the tail. `removeIf` makes one pass, copying the survivors forward, in O(n).

With a `List<Integer>`, `list.remove(1)` removes the element at position 1, while `list.remove(Integer.valueOf(1))` removes the first value equal to 1. The overload is chosen by the static type of the argument.

## Common mistakes

- Changing a list inside a for-each loop, which throws `ConcurrentModificationException`. It can happen with a single thread.
- Calling `contains` in a loop, which makes the whole thing quadratic. Put the values in a `HashSet` first.
- Treating `subList` as a copy. It is a view into the original.
- Calling `add` on a list made by `List.of`, which is unmodifiable.
- Using `LinkedList.get(i)` in a loop.

## What interviewers probe

Expect `ArrayList` versus `LinkedList` with costs for get, add at the end, insert in the middle and memory. The strong answer explains why the textbook advantage of the linked list mostly disappears: finding the position is linear, and pointer chasing defeats the CPU cache. For a queue, name `ArrayDeque`. Know that iterators are fail-fast on a best-effort basis only, so the exception is a debugging aid and not a concurrency guarantee.

## Check yourself

**Is `ArrayList` thread-safe?** No. Use `CopyOnWriteArrayList` when reads vastly outnumber writes, or guard it with a lock.

## Practice

Measure rather than recite. Append a million integers to an `ArrayList` and to a `LinkedList`, then iterate and sum each, and compare the times and heap use. The linked list costs a node object per element, several times the memory, and iterates more slowly although both loops are O(n).

Then write a method that removes duplicates while keeping first-seen order, using a `LinkedHashSet` or a `HashSet` alongside an output list, and explain why the version that calls `list.contains` is quadratic.

In an API, accept the most general type that works, often `Collection` or `List`, and return something callers cannot use to damage your state: `List.copyOf` or `Collections.unmodifiableList`. Note the difference, since the copy is a snapshot while the unmodifiable view still changes when the underlying list does.

## In one minute

`ArrayList` is the default: constant-time access, cheap appends and good cache behaviour. Shifting makes middle edits linear.
