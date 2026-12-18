## 1
### Store: an array with a count

Imagine a **notebook with 10 numbered pages**, where you've written on only the first 4. You keep a sticky note on the cover saying "pages used: 4". To add an entry you write on page 5 and change the note to 5. To read entry 3 you flip straight to page 3. You never have to count pages, because they're numbered and the note tells you where the writing ends.

That is an **`ArrayList`**: a plain array (the notebook) plus a number saying how much of it is in use (the sticky note). The caption: *"Elements sit in a backing array larger than the size."* The picture shows one box: `array (capacity 10)`.

### The two numbers: size and capacity

```java
List<String> names = new ArrayList<>();       // capacity 0 until the first add, then 10
names.add("Asha");                             // size 1, capacity 10
names.add("Bala");                             // size 2, capacity 10
```

- **size**: how many elements are really in the list (`names.size()`)
- **capacity**: how long the hidden array is; this is never shown through the `List` API

```
backing array (capacity 10):
 index:   0       1      2     3    4    5    6    7    8    9
        ["Asha", "Bala", null, null, null, null, null, null, null, null]
 size = 2           └── elements ──┘└──────────── spare room ──────────┘
```

Slots at `size` and beyond are `null` and invisible: `names.get(5)` throws `IndexOutOfBoundsException` even though the array has a slot 5, because index 5 is beyond `size`.

### The source in miniature

This is roughly what `java.util.ArrayList` holds:

```java
public class ArrayList<E> {
    Object[] elementData;     // the backing array
    int size;                  // number of elements actually used

    public E get(int index) {
        Objects.checkIndex(index, size);            // bounds-check against SIZE, not the array length
        return (E) elementData[index];
    }
    public boolean add(E e) {
        if (size == elementData.length) elementData = grow();
        elementData[size++] = e;
        return true;
    }
}
```

`get(i)` is therefore the array lookup you know: base address plus `i` times the reference size, **O(1)**.

### What each operation costs

| Operation | Cost | Why |
|---|---|---|
| `get(i)`, `set(i, x)` | **O(1)** | Direct array access |
| `add(x)` at the end | **O(1) amortised** | Write at index `size`; sometimes the array must grow (next step) |
| `add(i, x)` in the middle / front | **O(n)** | Shift all later elements right by one (`System.arraycopy`) |
| `remove(i)` | **O(n)** | Shift later elements left |
| `remove(Object)`, `contains`, `indexOf` | **O(n)** | Linear scan using `equals` |
| `size()`, `isEmpty()` | O(1) | A field |
| `clear()` | O(n) | Nulls out slots so the garbage collector can free the elements |
| `sort` | O(n log n) | TimSort |
| Iteration | O(n) | Sequential, cache-friendly |

Shifting is done by `System.arraycopy`, a fast native memory move (roughly 5–10 GB/s). Removing from the front of a 100,000-element list moves 100,000 references (~400–800 KB): about 50–100 µs. Do it in a loop of 100,000 removals and you spend several seconds. Remove from the **end** instead (`remove(size-1)`: O(1)), or use `ArrayDeque` if you need the front (a later lesson).

### Boxed numbers

`List<Integer>` stores **references to `Integer` objects**, not ints. Each element costs a 4-byte compressed reference plus a 16-byte `Integer` object (unless it's one of the cached −128..127). A million integers is ~20 MB versus 4 MB for an `int[]`. For huge numeric data, use a primitive array, or a primitive-collection library (Eclipse Collections, fastutil, HPPC).

### The other list: `LinkedList`

```java
List<String> linked = new LinkedList<>();       // doubly-linked list of nodes
```

Each element lives in a separate **node** object (`item`, `next`, `prev`: about 24 bytes plus the element). The theory: insertion/removal at a **known position** is O(1) (rewire two pointers). The practice:

| | `ArrayList` | `LinkedList` |
|---|---|---|
| `get(i)` | O(1) | **O(n)**: walk from the nearer end |
| Add at end | O(1) amortised | O(1) |
| Insert at front | O(n) (but with fast `arraycopy`) | O(1) |
| Insert in the middle **by index** | O(n) | **O(n)** to find the spot, then O(1) |
| Memory per element | ~4–8 bytes (reference) | ~24+ bytes plus pointer chasing |
| Cache behaviour | Excellent (contiguous) | Poor (scattered nodes) |
| Iteration | Fast | 3–10× slower for large lists (cache misses) |

The honest summary: **`ArrayList` wins in almost every real benchmark**, even for middle insertions, up to hundreds of thousands of elements, because shifting contiguous memory is faster than chasing pointers. `LinkedList`'s one genuine edge is O(1) insert/remove *through an iterator that's already positioned* (`ListIterator.add/remove`) on a very long list; and it implements `Deque` (but `ArrayDeque` is better for that too). Default to `ArrayList`.

### `List.of`, `Arrays.asList` and friends

| Creation | Behaviour |
|---|---|
| `new ArrayList<>(...)` | Mutable, growable |
| `List.of(a, b, c)` | **Immutable**, nulls rejected, compact |
| `List.copyOf(coll)` | Immutable copy |
| `Arrays.asList(arr)` | **Fixed-size** view backed by the array: `set` works (and writes through to the array), `add`/`remove` throw `UnsupportedOperationException` |
| `Collections.unmodifiableList(l)` | Read-only *view* of another list (changes to the original show through) |
| `Stream.toList()` | Unmodifiable list |
| `Collections.synchronizedList(l)` | Each call locked; iteration still needs manual locking |
| `CopyOnWriteArrayList` | Thread-safe; every write copies the array; for rare writes and many reads |

### Reading the diagram

One box: `array (capacity 10)`. **The box is the hidden array; the list you see is only the filled part of it.** Say what `size` and capacity are after adding three elements to a fresh `ArrayList`.

### What an interviewer will push on

*"How does `ArrayList` work internally?"* "It wraps an `Object[]` plus a size. `get` and `set` index the array directly, so they're O(1); adding at the end writes at `size` and occasionally grows the array; inserting or removing elsewhere shifts the tail with `System.arraycopy`, which is O(n)."

*"ArrayList or LinkedList?"* "ArrayList by default. LinkedList's O(1) inserts need an existing position, and its nodes cost memory and cache misses, so in practice ArrayList is faster even for many mid-list operations; for queue use cases `ArrayDeque` is better."

> **New words**
> - **`ArrayList`:** a resizable array-backed list.
> - **Backing array:** the hidden array holding the elements.
> - **Size / capacity:** elements in use / slots allocated.
> - **`LinkedList`:** a doubly-linked list of node objects.
> - **`System.arraycopy`:** fast native block copy.
> - **Boxing:** wrapping a primitive in an object.
> - **Unmodifiable view:** read-only window onto another collection.

### Check yourself

**1. After `new ArrayList<>()` and three adds, what are size and capacity?**
Size 3, capacity 10 (the default first allocation).

**2. Why is `remove(0)` in a loop over a big `ArrayList` slow?**
Each removal shifts every remaining element left, so n removals cost O(n²).

## 2
### Grow: copy to a bigger one

What happens when the notebook is full? The caption: *"When full, the array grows by about half and copies."* The picture adds `add (no room)` and `bigger array (copy 1.5x)`.

### Growth step by step

You have a list with capacity 10 and 10 elements, and you call `add`:

1. `size == elementData.length` → no room
2. Allocate a **new array** of capacity `old + old/2` (a 1.5× growth): `10 + 5 = 15`
3. **Copy** all 10 references into the new array (`Arrays.copyOf`)
4. Drop the old array (garbage)
5. Write the new element at index 10; size becomes 11

```
capacity 10 [full] ──▶ allocate 15 ──▶ copy 10 elements ──▶ add at index 10
```

The growth sequence from an empty list: 0 → 10 → 15 → 22 → 33 → 49 → 73 → 109 → 163 → 244 → 366 → … (each is `old + (old >> 1)`, the right shift dropping the fraction). To reach one million elements takes about 30 growth steps.

### Why multiply instead of adding a fixed amount

Suppose capacity grew by a **fixed 10** each time. Adding n elements causes n/10 copies, with sizes 10, 20, 30, …, n: total copying ≈ n²/20. For n = 1,000,000 that's 5 × 10¹⁰ element copies (minutes). Growing **geometrically** (×1.5) makes the copy sizes 10, 15, 22, 33, …, forming a geometric series whose sum is bounded by about 3n (the final size ÷ (1 − 1/1.5) = 3 × final).

```
total copies ≈ n × (1/(1.5 − 1)) = 2n  to  3n element copies for n appends
```

So building a list of n elements by repeated `add` costs **O(n)** in total, about 2–3 copies per element on average. Python lists and Go slices use similar schemes (Go ≈ 2× for small slices, ~1.25× for large ones; Java chooses 1.5×; C++ `std::vector` typically 2×, and MSVC 1.5×).

### Visualising amortised cost

Appends 1 through 11 for a list that starts at capacity 10:

```
append #   work
1–10       1 write each (fits)
11         copy 10 elements + 1 write   ← the expensive one
12–15      1 write each
16         copy 15 + 1 write
17–22      1 each
23         copy 22 + 1
...
```

Most appends are one step; a rare append is expensive, but the expensive ones become rarer as the list grows. **Amortised analysis** averages the cost over a sequence of operations: total work for n appends is ~3n, so the average per append is **O(1)**, even though the worst single append is O(n).

### Memory cost of growth

- During the copy both arrays exist: peak memory is `old + new = 2.5 × old` (in references: 4–8 bytes each)
- After growth up to 50% of the new array is unused
- The old array becomes garbage, adding pressure to the allocator and GC (a 100 MB list growing to 150 MB means a 150 MB allocation and a 100 MB discard)
- Large arrays go straight to the old generation (in some collectors, "humongous" objects in G1), so frequent growth of huge lists is hard on the GC

### Controlling capacity

If you **know** the size, say so:

```java
var list = new ArrayList<Order>(10_000);      // initial capacity: no growth copies at all up to 10,000
list.ensureCapacity(50_000);                   // grow once, up front
list.trimToSize();                             // release spare capacity (rarely useful)
var copy = new ArrayList<>(source);            // sized exactly from the source collection
```

Pre-sizing removes the ~2–3 copies per element and the garbage, helpful for large lists in hot paths. For small lists (under a few hundred) it makes no measurable difference: don't clutter code with it unless profiling points there. The `new ArrayList<>(int)` argument must be non-negative; an absurd value (2 billion) will allocate gigabytes or throw `OutOfMemoryError`.

The maximum size is about `Integer.MAX_VALUE - 8` elements (~2.1 billion); an array can't be longer than that.

### Shrinking: it doesn't

`remove` and `clear` don't shrink the array. A list that once held 5 million elements and now holds 5 still holds a 5-million-slot array (20–40 MB) until `trimToSize()` or you replace the list. A long-lived cache or buffer that spikes can hold memory unexpectedly; recreate it or call `trimToSize()` after a spike.

### Removing elements safely: iteration and mutation

Growth is internal, but another list hazard is **modifying while iterating**:

```java
for (String s : names) {
    if (s.startsWith("A")) names.remove(s);       // ConcurrentModificationException (usually)
}
```

`ArrayList` keeps a **modCount**, incremented by every structural change (add, remove, clear). An iterator remembers the count it started with and checks it on each `next()`; a mismatch throws **`ConcurrentModificationException`** (CME). It is a **fail-fast** design: better to throw than to return garbage. (Despite the name, it often occurs in single-threaded code, like the loop above.)

Safe alternatives:

```java
names.removeIf(s -> s.startsWith("A"));                 // best: one pass, O(n), no CME

var it = names.iterator();
while (it.hasNext()) { if (it.next().startsWith("A")) it.remove(); }   // iterator's own remove

var kept = names.stream().filter(s -> !s.startsWith("A")).toList();    // build a new list

for (int i = names.size() - 1; i >= 0; i--) if (...) names.remove(i);  // iterate backwards by index
```

`removeIf` on `ArrayList` is also **O(n)** overall (it compacts in one pass), whereas repeated `remove(Object)` is O(n²).

Another trap: `list.remove(int index)` versus `list.remove(Object o)`:

```java
List<Integer> xs = new ArrayList<>(List.of(10, 20, 30));
xs.remove(1);                       // removes the element at INDEX 1 → [10, 30]
xs.remove(Integer.valueOf(10));     // removes the VALUE 10 → [30]
```

### Concurrency: not thread-safe

`ArrayList` has no synchronisation. Two threads calling `add` can lose elements, corrupt `size`, or throw `ArrayIndexOutOfBoundsException` during a concurrent grow. Options: confine a list to one thread, use `CopyOnWriteArrayList` (read-heavy), a `ConcurrentLinkedQueue`, `Collections.synchronizedList` (with manual locking for iteration), or a blocking queue for hand-off.

### Reading the diagram

Three boxes: `array (capacity 10)`, `add (no room)` and `bigger array (copy 1.5x)`. **The arrows flow left to right: the array is full, the add triggers a copy into a bigger array, and the old one is discarded.** Say what the capacity becomes after the 11th element is added to a list of capacity 10.

### What an interviewer will push on

*"What happens when an ArrayList is full?"* "It allocates a new array about 1.5 times as large, copies the elements across, and continues; the old array becomes garbage. Growing geometrically rather than by a constant keeps the total copying linear in the number of adds."

*"Why do you get `ConcurrentModificationException` removing in a for-each loop?"* "Structural changes bump a modification count, and the iterator checks it and fails fast. I use `removeIf`, the iterator's own `remove`, or build a filtered copy."

> **New words**
> - **Grow / resize:** allocate a larger array and copy.
> - **Geometric growth:** multiplying capacity by a constant factor.
> - **Amortised cost:** average per operation over a sequence.
> - **`modCount`:** a counter of structural modifications.
> - **Fail-fast:** detect misuse early by throwing.
> - **`ConcurrentModificationException`:** thrown when a collection changes during iteration.
> - **Pre-sizing:** choosing the initial capacity up front.

### Check yourself

**1. What is the new capacity when a full `ArrayList` of capacity 22 grows?**
33 (`22 + 22/2`).

**2. Why does growing by ×1.5 beat growing by +10?**
Copy work totals O(n) with geometric growth, versus O(n²) when adding a constant each time.

## 3
### Cost: cheap on average

The conclusion of the analysis. The caption: *"Occasional copies spread over many appends."* The picture's final box: `amortised (O(1))`.

### Amortised O(1), made concrete

Measure it yourself:

```java
long t0 = System.nanoTime();
var list = new ArrayList<Integer>();
for (int i = 0; i < 10_000_000; i++) list.add(i);
long ms = (System.nanoTime() - t0) / 1_000_000;           // ~60–150 ms: roughly 6–15 ns per add
```

About 10 nanoseconds per append on average, including all the copying and garbage. If each append were O(n) the same loop would take hours. Two cautions: boxing allocates an `Integer` each time (that's much of the cost), and the occasional growth shows up as a latency **spike**: the one append that copies a 30-million-element array pauses for ~50 ms. For throughput that's fine; for a **latency-sensitive** path (a trading engine, a request handler with a 5 ms p99), pre-size or use a preallocated structure.

### When "amortised" isn't enough

Amortised cost describes the *average*; a **single** operation can still be slow. Things to consider:

- **Tail latency:** one request pays for the big copy; p99/p99.9 suffer
- **Memory spikes:** peak = 2.5× the list while copying; containers with tight limits can be OOM-killed during growth
- **Garbage:** a rapidly growing list creates a trail of discarded arrays; in G1, arrays over half a region (e.g. >1 MB with 2 MB regions) are "humongous" allocations that are costly

Mitigations: pre-size, reuse lists (`clear()` keeps capacity), batch, stream to a sink instead of buffering everything, or use chunked structures.

### Iteration: the other half of "lists"

Four ways to walk a list:

```java
for (int i = 0; i < list.size(); i++) { var x = list.get(i); }     // index loop: fine for ArrayList, O(n²) for LinkedList!
for (var x : list) { ... }                                          // enhanced for: uses an Iterator; best default
list.forEach(x -> ...);                                             // internal iteration
for (var it = list.listIterator(); it.hasNext(); ) { var x = it.next(); it.remove()/set()/add(); }  // when you need to modify
```

The enhanced `for` works on any `Iterable` and is the safe default. Index loops on `LinkedList` are a classic **accidental O(n²)**: each `get(i)` walks from the end.

### `Iterator` and `Iterable`

```java
public interface Iterator<E> { boolean hasNext(); E next(); default void remove() {...} }
public interface Iterable<T> { Iterator<T> iterator(); }
```

Anything implementing `Iterable` works in a for-each loop. Implementing it for your own class (a tree, a paginated API) lets callers loop naturally. Iterators are single-pass, forward-only (except `ListIterator`, which goes both ways), and generally **not thread-safe**.

### Sublists and views

```java
List<Integer> window = list.subList(10, 20);       // a VIEW onto positions 10..19
window.clear();                                     // removes those elements from the original list!
```

`subList` doesn't copy; it's a window. Structurally modifying the original while holding a sublist makes the sublist throw CME on later use. Copy if you want independence: `new ArrayList<>(list.subList(10, 20))`. Handy trick: `list.subList(a, b).clear()` is an O(n) bulk range removal.

### Sorting and searching a list

```java
list.sort(Comparator.comparing(Order::total).reversed());      // stable TimSort
Collections.sort(list);                                         // natural order, same algorithm
int pos = Collections.binarySearch(sorted, key);                // O(log n) on an ArrayList; only on SORTED lists
Collections.reverse(list); Collections.shuffle(list); Collections.swap(list, i, j);
```

`binarySearch` on a `LinkedList` is slow (O(n) steps for positional access). Arrays-of-primitives sorting uses dual-pivot quicksort; objects use TimSort, which is **stable** and fast on partly sorted data (next lessons).

### Choosing a list: a decision table

| Need | Use |
|---|---|
| General sequential storage, random access | `ArrayList` |
| Queue or stack (add/remove at the ends) | `ArrayDeque` |
| A fixed set of elements known up front | `List.of(...)` (immutable) |
| Many removals from the middle during iteration | `removeIf`, or a `LinkedList` iterator for huge lists |
| Read-mostly, thread-safe | `CopyOnWriteArrayList` |
| Lots of primitives | `int[]` or a primitive-collection library |
| Uniqueness required | `Set`, not `List` with `contains` (which is O(n)) |
| Look up by key | `Map` |
| Ordered with fast insertion by value | `TreeSet` / `PriorityQueue` |

A common anti-pattern: `if (!list.contains(x)) list.add(x);` in a loop: O(n²). Use a `Set` (or `LinkedHashSet` to keep insertion order).

### Interview-style complexity table (average)

| | ArrayList | LinkedList | ArrayDeque |
|---|---|---|---|
| get(i) | O(1) | O(n) | n/a |
| add(end) | O(1)* | O(1) | O(1)* |
| add(front) | O(n) | O(1) | O(1)* |
| remove(front) | O(n) | O(1) | O(1) |
| remove(end) | O(1) | O(1) | O(1) |
| contains | O(n) | O(n) | O(n) |

*amortised

### The whole answer, in one minute

> "An `ArrayList` is an array plus a size. Reading and writing by index is O(1), and a scan is cache-friendly. When the array is full it allocates one about 1.5 times larger and copies, so adds at the end are amortised O(1): the total copying across n adds is a few times n, though a single add can be slow, which matters for tail latency, so I pre-size when I know the count. Inserting or removing in the middle shifts the tail, O(n). Despite its theory, `LinkedList` loses in practice to its pointer-chasing and memory overhead, so I use `ArrayList`, `ArrayDeque` for queues, and `removeIf` or an iterator to remove during iteration to avoid `ConcurrentModificationException`."

### Reading the diagram

Four boxes: `array (capacity 10)`, `add (no room)`, `bigger array (copy 1.5x)` and `amortised (O(1))`. **The first three are one growth event; the last box is the verdict after averaging many events: cheap.** Say what "amortised" hides about the single add that triggers the copy.

### What an interviewer will push on

*"What's the time complexity of `add` on an `ArrayList`?"* "O(1) amortised: most adds just write into spare capacity, and the occasional growth copies the array, but because capacity grows geometrically the total copy work is linear in the number of adds. A single add can still be O(n), which matters for latency."

*"How would you remove all elements matching a condition from a big list?"* "`removeIf`: it does one pass and compacts the array in O(n). Removing in a loop with `remove(i)` is O(n²), and removing inside a for-each throws `ConcurrentModificationException`."

> **New words**
> - **Amortised O(1):** constant average cost over many operations.
> - **Tail latency:** the slowest few percent of requests.
> - **Humongous allocation:** a very large object that G1 handles specially.
> - **`Iterator` / `Iterable`:** the protocol behind for-each loops.
> - **`subList`:** a view onto part of a list.
> - **`ListIterator`:** a bidirectional iterator that can modify.
> - **Stable sort:** equal elements keep their relative order.

### Check yourself

**1. Why is an index `for` loop over a `LinkedList` slow?**
Each `get(i)` walks the nodes, so the loop is O(n²).

**2. How do you avoid a latency spike from `ArrayList` growth?**
Pre-size it with `new ArrayList<>(expectedSize)` or `ensureCapacity`.
