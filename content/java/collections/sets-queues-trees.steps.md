## 1
`ArrayDeque` is a circular array with a head and a tail index, so adding or removing at either end is O(1) with no node allocation. Use `offer` and `poll` for a queue, `push` and `pop` for a stack. It is preferred over `Stack` and `LinkedList`, and it does not allow null elements.

## 2
`PriorityQueue` is a binary heap: `offer` and `poll` cost O(log n), `peek` O(1). Only the head is guaranteed to be smallest, and iterating it does not give sorted order. For the ten largest of a stream, keep a min-heap of size ten and drop the root when a larger value arrives.

## 3
`TreeMap` is a balanced search tree. `floorKey(x)` returns the greatest key not above x and `ceilingKey(x)` the smallest not below it, something a hash map cannot do. Typical uses are price tiers, finding which time range a timestamp falls in, and consistent hashing rings.
