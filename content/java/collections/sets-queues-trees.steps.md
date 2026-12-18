## 1
### Queues: first in, first out

Think of the **queue at a Mumbai local train ticket counter**: people join at the back, and the person at the front is served first. Add at one end, remove at the other. Now think of a **stack of plates** in a canteen: you add and remove at the *same* end (the top). Both are everyday structures, and Java's **`Deque`** ("double-ended queue", pronounced "deck") covers both: you can add and remove at either end.

The caption: *"`ArrayDeque` adds and removes at either end."* The picture shows one box: `deque (both ends)`.

### The interfaces

```
Collection
 ├── List     ordered, indexed, duplicates allowed
 ├── Set      no duplicates
 └── Queue    holds elements for processing, usually FIFO
      └── Deque   queue at both ends (also a stack)
Map  (separate hierarchy: key → value)
```

| Interface | Idea | Key methods |
|---|---|---|
| `Queue<E>` | FIFO | `offer(e)` / `add(e)`, `poll()` / `remove()`, `peek()` / `element()` |
| `Deque<E>` | Both ends | `addFirst/addLast`, `pollFirst/pollLast`, `peekFirst/peekLast`, `push/pop` |

Each queue operation comes in **two flavours**:

| Operation | Throws on failure | Returns special value |
|---|---|---|
| Insert | `add(e)` (exception if full) | `offer(e)` (`false` if full) |
| Remove | `remove()` (exception if empty) | `poll()` (`null` if empty) |
| Examine | `element()` | `peek()` |

Prefer `offer/poll/peek` for ordinary code, because `poll()` returning `null` when empty is easy to handle. (Note: `null` isn't allowed as an element in most queues, since `null` means "empty".)

### `ArrayDeque`: the default

```java
Deque<Integer> q = new ArrayDeque<>();
q.offerLast(1); q.offerLast(2); q.offerLast(3);     // add at the back  → [1, 2, 3]
q.pollFirst();                                       // remove from the front → 1; now [2, 3]

Deque<String> stack = new ArrayDeque<>();
stack.push("a"); stack.push("b");                    // push = addFirst
stack.pop();                                          // "b"  (LIFO)
```

How it works: a **circular array** (ring buffer) with two indices, `head` and `tail`. Adding at the tail moves `tail` forward (wrapping around), removing from the head moves `head` forward. No shifting, no per-element nodes.

```
 index:   0   1   2   3   4   5   6   7
        [ _ | _ | C | D | E | _ | _ | _ ]
                  ↑head        ↑tail      (elements C, D, E; wrapping when the end is reached)
```

All the end operations are **O(1) amortised** (occasionally the array doubles), memory-compact, cache-friendly. It's the recommended implementation for both queues and stacks. Compared:

| | `ArrayDeque` | `LinkedList` | `Stack` (legacy) | `Vector` (legacy) |
|---|---|---|---|---|
| As queue / deque | **Best** | OK, heavy | n/a | n/a |
| As stack | **Best** | OK | Synchronised, slow, index-based API | |
| Nulls | Not allowed | Allowed | | |
| Thread-safe | No | No | Yes (coarse) | Yes (coarse) |

Don't use `java.util.Stack` or `Vector` in new code.

### Classic uses

```java
// Breadth-first search: queue
Deque<Node> frontier = new ArrayDeque<>(List.of(start));
Set<Node> seen = new HashSet<>(List.of(start));
while (!frontier.isEmpty()) {
    Node n = frontier.pollFirst();
    for (Node next : n.neighbours()) if (seen.add(next)) frontier.offerLast(next);
}

// Depth-first search / undo history / balanced brackets: stack
Deque<Character> open = new ArrayDeque<>();
for (char c : s.toCharArray()) {
    if ("([{".indexOf(c) >= 0) open.push(c);
    else if (open.isEmpty() || !matches(open.pop(), c)) return false;
}
return open.isEmpty();

// Sliding window maximum: deque of indices (monotonic deque) → O(n)
```

Also: task queues in a single thread, round-robin scheduling, rate-limit windows (queue of timestamps), LRU lists.

### Thread-safe and blocking queues

For hand-off between threads (producer–consumer lesson):

| Class | Behaviour |
|---|---|
| `ConcurrentLinkedQueue` / `ConcurrentLinkedDeque` | Lock-free, unbounded, non-blocking |
| `ArrayBlockingQueue` | Bounded, blocking `put/take`, one lock |
| `LinkedBlockingQueue` | Optionally bounded, separate locks for head and tail |
| `PriorityBlockingQueue` | Blocking priority queue |
| `SynchronousQueue` | Zero capacity: direct hand-off |
| `DelayQueue` | Elements become available after a delay |
| `LinkedBlockingDeque` | Blocking deque |
| `LinkedTransferQueue` | Hand-off with optional waiting |

Always prefer a **bounded** queue between components, so overload becomes back-pressure instead of an out-of-memory error.

### Sets

A `Set` holds unique elements. The three common ones:

| Set | Ordering | Cost | Backed by |
|---|---|---|---|
| `HashSet` | None | O(1) | A `HashMap` (elements are keys) |
| `LinkedHashSet` | Insertion order | O(1) | `LinkedHashMap` |
| `TreeSet` | Sorted | O(log n) | `TreeMap` (red-black tree) |
| `EnumSet` | Enum order | O(1), a bit vector | |
| `Set.of(...)` | Unspecified, immutable | | |

```java
Set<String> seen = new HashSet<>();
if (!seen.add(word)) System.out.println("duplicate: " + word);       // add returns false if already present
```

`seen.add(x)` returning a boolean makes "first time seeing this?" a single operation. `retainAll`, `addAll` and `removeAll` give set intersection, union and difference.

### Reading the diagram

One box: `deque (both ends)`. **Both ends are doors; elements enter and leave at either.** Say which end you push and pop for a stack, and which two ends for a queue.

### What an interviewer will push on

*"What would you use for a queue or stack in Java?"* "`ArrayDeque`: a resizable circular array with O(1) amortised operations at both ends, more compact and faster than `LinkedList`, and it replaces the legacy `Stack` class. For cross-thread hand-off I'd use a bounded `BlockingQueue`."

*"Difference between `offer` and `add` on a queue?"* "Both insert; when the queue is capacity-restricted `add` throws and `offer` returns false. Likewise `remove` throws on empty while `poll` returns null."

> **New words**
> - **Queue (FIFO):** first in, first out.
> - **Deque:** a queue you can use at both ends.
> - **Stack (LIFO):** last in, first out.
> - **Ring buffer (circular array):** an array treated as wrapping around.
> - **Monotonic deque:** a deque kept in sorted order for sliding windows.
> - **Back-pressure:** slowing producers when the queue is full.
> - **Set:** a collection with no duplicates.

### Check yourself

**1. Which class should replace `java.util.Stack` in new code?**
`ArrayDeque`, using `push` and `pop`.

**2. What does `queue.poll()` return on an empty queue?**
`null`, rather than throwing.

## 2
### Priority: most urgent first

Sometimes the next item isn't the oldest but the **most important**. Think of the **emergency room**: patients are seen by urgency, not arrival time. The caption: *"A heap keeps the minimum at the top."* The picture adds `heap (smallest first)` and `tree (sorted keys)`.

### `PriorityQueue`

```java
PriorityQueue<Task> pq = new PriorityQueue<>(Comparator.comparingInt(Task::priority));
pq.offer(new Task("email", 5));
pq.offer(new Task("outage", 1));
pq.offer(new Task("report", 3));
pq.poll();     // outage (priority 1: the smallest comes out first)
pq.peek();     // report (the next smallest) without removing
```

By default the **smallest** element (by natural order or the comparator) is at the head. For a max-heap, reverse the comparator: `new PriorityQueue<>(Comparator.reverseOrder())`.

### How a binary heap works

A heap is a **complete binary tree** stored in an array, with the rule: *every parent is ≤ both its children* (a **min-heap**). So the minimum is always at index 0.

```
array:  [ 1, 3, 2, 7, 5, 4 ]

tree:        1
           /   \
          3     2
         / \   /
        7   5 4

index relationships: parent(i) = (i-1)/2,  left(i) = 2i+1,  right(i) = 2i+2
```

**Insert** (`offer`): put the new element at the end, then **sift up**: while it's smaller than its parent, swap with it. Cost O(log n) (at most the tree height).

```
offer(0) into [1, 3, 2, 7, 5, 4]:
  place at the end (index 6)      → [1, 3, 2, 7, 5, 4, 0]
  parent of index 6 is index 2 (value 2); 0 < 2, swap → [1, 3, 0, 7, 5, 4, 2]
  parent of index 2 is index 0 (value 1); 0 < 1, swap → [0, 3, 1, 7, 5, 4, 2]
  index 0 has no parent: done
```

**Remove-min** (`poll`): take the root, move the last element to the root, then **sift down**: swap with the smaller child until the order holds. Cost O(log n).

**`peek`** is O(1). **Build a heap from n elements** in O(n) (`new PriorityQueue<>(collection)`, Floyd's heapify), cheaper than n inserts at O(n log n).

| Operation | Cost |
|---|---|
| `peek()` | O(1) |
| `offer(e)`, `poll()` | O(log n) |
| `remove(Object)`, `contains` | **O(n)** (a heap isn't searchable) |
| Iteration | **Not in sorted order** (array order) |
| Update priority of an existing item | Remove (O(n)) and re-insert, or use lazy deletion |

### Where priority queues shine

**Top-K elements.** To keep the 10 largest values of a stream of a billion numbers, keep a **min-heap of size 10**: for each new value, if it's larger than the heap's minimum, replace the minimum. Memory O(k), time O(n log k), versus sorting everything at O(n log n) and holding it all in memory.

```java
PriorityQueue<Long> topK = new PriorityQueue<>();               // min-heap: smallest of the top-K is at the head
for (long x : stream) {
    if (topK.size() < K) topK.offer(x);
    else if (x > topK.peek()) { topK.poll(); topK.offer(x); }
}
```

**Merging K sorted lists**: a heap of each list's current head; poll the smallest, then push that list's next element: O(N log K).

**Dijkstra's shortest paths**: always expand the closest unvisited node.

**Schedulers and timers**: the next task to run is the one with the earliest deadline (`ScheduledThreadPoolExecutor` uses a heap-like delay queue).

**Event simulation, median maintenance** (two heaps), **A\*** search, compression (Huffman coding).

### Pitfalls

- **Ties:** `PriorityQueue` is **not stable**: equal-priority elements may come out in any order. For FIFO within a priority, add a sequence number to the comparator: `comparingInt(Task::priority).thenComparingLong(Task::seq)`
- **Mutating an element's priority while it's in the queue** breaks the heap order silently, like mutating a hash key. Remove, change, and re-add
- **Comparator must be consistent** (no overflow): `(a, b) -> a.p - b.p` can overflow for large or negative values; use `Integer.compare`
- **Not thread-safe:** use `PriorityBlockingQueue`
- **Unbounded:** there's no capacity limit; a flood of items grows memory
- **Iteration/`toString`** shows internal array order, not sorted order; poll repeatedly for sorted output

### `TreeMap` / `TreeSet`: sorted structures

When you need the data **sorted by key at all times**, with lookups and range queries, use a tree:

```java
TreeMap<Integer, String> prices = new TreeMap<>();
prices.put(100, "tea"); prices.put(250, "lunch"); prices.put(60, "bus");
prices.firstKey();                     // 60
prices.lastEntry();                    // 250=lunch
```

A `TreeMap` is a **red-black tree**: a self-balancing binary search tree whose height stays ≤ 2 log₂(n+1). Every node's left subtree holds smaller keys and the right subtree larger keys, so you can find any key by going left or right: O(log n).

```
         100
        /    \
      60      250
```

| Operation | `HashMap` | `TreeMap` |
|---|---|---|
| `get`, `put`, `remove` | O(1) avg | **O(log n)** |
| Iterate in key order | Not supported | **O(n), sorted** |
| `first`, `last`, `floor`, `ceiling`, range | Not supported | **O(log n)** |
| Memory per entry | ~32–48 B | ~40 B (node with parent, left, right, colour) |
| Needs | `hashCode` + `equals` | `Comparable` or a `Comparator` |

For 1 million keys, `HashMap` lookups take ~50–100 ns; `TreeMap` about ~300–600 ns (about 20 levels deep, with cache misses). Choose `TreeMap` only when you need order or neighbour queries.

### Reading the diagram

Three boxes: `deque (both ends)`, `heap (smallest first)` and `tree (sorted keys)`. **Each box is a different promise: the deque promises order of arrival, the heap promises the smallest is on top, the tree promises everything is sorted.** Say which one gives you the ten largest values of a stream in memory O(10).

### What an interviewer will push on

*"How does a `PriorityQueue` work and what are its costs?"* "A binary min-heap in an array: `offer` appends and sifts up, `poll` removes the root, moves the last element up and sifts down, both O(log n), and `peek` is O(1). It's not searchable or sorted for iteration, and it isn't stable."

*"How do you find the top K items from a huge stream?"* "A min-heap of size K: for each item, if it beats the heap's minimum, replace it. That's O(n log K) time and O(K) memory, instead of sorting everything."

> **New words**
> - **Heap:** a tree where each parent is ≤ its children.
> - **Sift up / sift down:** moving an element to restore heap order.
> - **Heapify:** building a heap from n items in O(n).
> - **Red-black tree:** a self-balancing search tree.
> - **Complete binary tree:** all levels full except possibly the last.
> - **Stable:** equal elements keep their input order.
> - **Top-K:** the K largest or smallest items.

### Check yourself

**1. Which element does `PriorityQueue.poll()` return by default?**
The smallest according to natural order or the supplied comparator.

**2. Why is iterating a `PriorityQueue` not a sorted traversal?**
It walks the heap's array layout, which only guarantees parent ≤ children, not a total order.

## 3
### Sorted: nearest key

The special power of trees. The caption: *"`floorKey` and `ceilingKey` find neighbours in O(log n)."* The picture's last box: `query (next after x)`.

### Neighbour queries

A hash map can answer "is key 137 present?" but not "what's the **largest key ≤ 137**?" without scanning every key. A `TreeMap` answers in O(log n) by walking down the tree:

```java
TreeMap<Integer, String> bands = new TreeMap<>();
bands.put(0, "free");
bands.put(100, "silver");
bands.put(500, "gold");
bands.put(2000, "platinum");

bands.floorEntry(137);        // 100=silver   greatest key ≤ 137    ← "which band is a 137-point customer in?"
bands.floorKey(137);          // 100
bands.ceilingKey(137);        // 500          smallest key ≥ 137
bands.lowerKey(100);          // 0            strictly less
bands.higherKey(100);         // 500          strictly greater
bands.headMap(500);           // {0, 100}     keys < 500        (a live view)
bands.tailMap(500, true);     // {500, 2000}
bands.subMap(100, 2000);      // {100, 500}   [from, to)
bands.firstKey(); bands.lastKey(); bands.pollFirstEntry();
bands.descendingMap();
```

All of these are O(log n); the `headMap`/`tailMap`/`subMap` results are **views**: constant-time to create, backed by the original.

### The classic use cases

**1. Tiers and rate tables** (as above): "the band whose lower bound is ≤ the amount". No `if/else` ladders; add a tier by adding an entry.

**2. Time-series lookups**: "the latest price at or before time t":

```java
TreeMap<Instant, Price> history = new TreeMap<>();
Price at(Instant t) { var e = history.floorEntry(t); return e == null ? null : e.getValue(); }
```

**3. Interval and scheduling problems**: "is there a meeting overlapping [s, e)?" — find the floor of `s` and the ceiling of `s` and check neighbours (LeetCode's "My Calendar" family).

**4. Order books and leaderboards**: bids sorted high to low, asks low to high; "best price ≥ x".

**5. Consistent hashing ring**: a `TreeMap<Integer, Server>` of hash positions; `ceilingEntry(hash(key))` finds the next server clockwise (wrapping to `firstEntry()`). This is how many distributed caches map keys to nodes.

```java
Server pick(String key) {
    int h = hash(key);
    var e = ring.ceilingEntry(h);
    return (e != null ? e : ring.firstEntry()).getValue();      // wrap around the ring
}
```

**6. Range counting / deduplicated sorted data**: `TreeSet.subSet(a, b).size()` (note: `size()` of a subset view is O(n); for fast rank queries use an order-statistics tree or a Fenwick tree).

### `TreeSet`

```java
TreeSet<Integer> ids = new TreeSet<>(List.of(10, 40, 70));
ids.floor(50);        // 40
ids.ceiling(50);      // 70
ids.headSet(40, true);// {10, 40}
```

Same API on elements. `NavigableSet` / `NavigableMap` are the interfaces.

### Ordering requirements

A sorted structure needs a **total order** consistent with equality:

- Elements/keys must be `Comparable`, or you pass a `Comparator`
- The comparator must be consistent: `compare(a,b)` and `compare(b,a)` with opposite signs; transitive
- **Two keys that compare equal (0) are treated as the same key**: `TreeSet<String>` with a case-insensitive comparator merges "A" and "a"
- If `compareTo` isn't consistent with `equals`, the set breaks the `Set` contract (the `BigDecimal` "1.0" vs "1.00" example)
- Don't mutate keys' sort fields while stored
- `null` keys throw `NullPointerException` (with natural ordering)

### Costs and when not to use a tree

| Need | Better choice |
|---|---|
| Just lookups by key | `HashMap` (faster) |
| Insertion order | `LinkedHashMap` |
| Few elements, sorted once | A sorted `ArrayList`/array and `Collections.binarySearch` (more compact, cache-friendly, but O(n) inserts) |
| Concurrent sorted map | `ConcurrentSkipListMap` (lock-free skip list; O(log n)) |
| Persistent, huge, disk-based sorted data | A database index (B-tree) |
| Top-K only | `PriorityQueue` |
| Frequent rank queries ("what's the k-th smallest?") | Order-statistic tree, Fenwick/segment tree |

**B-trees** (in databases) are the disk-friendly cousin of this: a node with hundreds of children means 3–4 levels for billions of rows. The same "sorted, floor/ceiling" idea powers a SQL index range scan, `WHERE price BETWEEN 100 AND 500`, and an LSM-tree's sorted runs.

### Choosing the right collection: a decision guide

```
Need key → value lookup?
   yes → order needed?  no: HashMap | insertion: LinkedHashMap | sorted/ranges: TreeMap | threads: ConcurrentHashMap
   no  → unique elements?
           yes → HashSet | LinkedHashSet | TreeSet (sorted)
           no  → access by index? yes: ArrayList
                  process in arrival order: ArrayDeque (queue)  |  most-urgent-first: PriorityQueue
                  stack: ArrayDeque
```

And ask: *"What are the expected sizes, the read/write ratio and the thread-safety needs?"* before picking.

### The whole answer, in one minute

> "For FIFO or LIFO I use `ArrayDeque`, a circular array with O(1) operations at both ends, instead of `LinkedList` or the legacy `Stack`; across threads I use a bounded blocking queue so overload becomes back-pressure. When the next item should be the most urgent I use a `PriorityQueue`, a binary heap in an array with O(log n) insert and remove, O(1) peek, not searchable or stable; a min-heap of size K gives top-K of a stream in O(n log K). When data must stay sorted I use a `TreeMap` or `TreeSet`, a red-black tree with O(log n) operations that supports `floorKey`, `ceilingKey` and range views: tier tables, time-series lookups, interval checks and consistent hashing rings. Otherwise a hash map or set is faster. Whatever I choose, keys need a consistent `compareTo` or `equals`."

### Reading the diagram

Four boxes: `deque (both ends)`, `heap (smallest first)`, `tree (sorted keys)` and `query (next after x)`. **The last box asks the tree a question a hash map can't answer: the nearest key to x.** Say which method answers "the cheapest tier at or above 137 points" on the tier map.

### What an interviewer will push on

*"When would you use a TreeMap over a HashMap?"* "When I need keys in sorted order or neighbour and range queries: floor and ceiling lookups, sub-maps, first and last. Operations are O(log n) instead of O(1), so for plain lookups I'd use a HashMap."

*"How would you implement consistent hashing?"* "Put server positions on a hash ring in a TreeMap; for a key, take `ceilingEntry(hash(key))`, wrapping to the first entry if none, so adding or removing a server only remaps the keys in its segment."

> **New words**
> - **Navigable map/set:** a sorted collection with floor/ceiling operations.
> - **`floorKey` / `ceilingKey`:** greatest ≤ x / smallest ≥ x.
> - **View:** a live window onto part of a collection.
> - **Total order:** every pair of elements is comparable consistently.
> - **Skip list:** a layered sorted list used for concurrent sorted maps.
> - **B-tree:** a wide, disk-friendly balanced tree.
> - **Consistent hashing:** mapping keys to nodes on a ring.

### Check yourself

**1. Which `TreeMap` method finds the largest key ≤ x?**
`floorKey(x)` (or `floorEntry(x)` for the entry).

**2. Why might two strings count as the same key in a `TreeSet`?**
If the comparator returns 0 for them, for example a case-insensitive ordering, the set treats them as equal.
