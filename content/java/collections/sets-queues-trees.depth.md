## Going deeper

`HashSet` is a `HashMap` without values, `LinkedHashSet` remembers insertion order and `TreeSet` keeps elements sorted, offering `floor`, `ceiling` and range views in logarithmic time. `ArrayDeque` is the default stack and queue. `PriorityQueue` is a binary heap: cheap to take the smallest, unordered when iterated and linear to remove an arbitrary element. `EnumSet` is a bit vector. A `List<Integer>` or `Set<Integer>` stores boxed objects, several times the memory of an `int[]`, which matters in the millions.

## Harder questions, answered

**Why does a `TreeSet` treat two unequal objects as one?** It uses the comparator, not `equals`; a comparator on surname alone drops the second person with that name. Add a unique tie-breaker.

**Which structure for "expire the oldest first"?** A `LinkedHashMap` in access order for a simple least-recently-used cache, a priority queue ordered by expiry time for deadlines, or a library cache once concurrency and size limits matter.

## A worked example

Finding which price tier an order falls in is a one-line lookup with a sorted map:

```java
var tiers = new TreeMap<Integer, Double>();
tiers.put(0, 0.0);
tiers.put(1_000, 0.05);
tiers.put(5_000, 0.10);

double discount = tiers.floorEntry(amount).getValue();
```

An amount of 3,200 finds the entry at 1,000 and gets 5%. The same shape maps an IP address to a range, or a hash to the next server on a ring using `ceilingEntry`, wrapping to `firstEntry` when there is none.

A sliding-window rate limiter uses a deque: add the current timestamp at the tail, drop timestamps older than a minute from the head, and allow the request if the size is under the limit.

## Common mistakes

- Iterating a `PriorityQueue` and expecting sorted output. Poll repeatedly instead.
- Forgetting that the default heap is a min-heap. Pass `Comparator.reverseOrder()` for a max-heap.
- Putting objects with no natural order into a `TreeSet`, which throws `ClassCastException`.
- Changing a field used for ordering while the object is inside a heap or tree.
- Using `HashSet` and expecting insertion order. `LinkedHashSet` keeps it.

## What interviewers probe

The question is usually a design in disguise: which structure answers these operations fastest? Name the operations first, then choose. Membership alone means a hash set; order or nearest-neighbour means a tree at O(log n); always taking the most urgent means a heap; first in, first out means a deque. Be ready to say that removing an arbitrary element from a heap is O(n).

## Check yourself

**How would you get both insertion order and fast eviction of the oldest entry?** `LinkedHashMap` with `removeEldestEntry` gives a small LRU cache in a few lines, though a real service should use a cache library with expiry and metrics.

## Practice

Build a task scheduler with a `PriorityQueue` ordered by due time, then add cancellation and notice that removing an arbitrary element is linear; keep a set of cancelled IDs and skip them when they reach the head. Build a rate limiter with an `ArrayDeque` of timestamps. Build a leaderboard with a `TreeSet` of score and player, updating by removing and re-adding.

Each exercise shows a limit of the structure, and naming the limit is what distinguishes a considered answer. Also know which of these are safe across threads: none are. `ConcurrentHashMap.newKeySet`, `LinkedBlockingQueue` and `ConcurrentSkipListMap` are the concurrent counterparts.

## In one minute

Pick by operation: hash for membership, tree for order, heap for urgency, deque for ends.
