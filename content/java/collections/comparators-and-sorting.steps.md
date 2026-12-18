## 1
### Order: define "before"

Think of **arranging a class photo**: the teacher says "tallest at the back". To sort the children, you only need one rule that takes two children and says who goes first. You don't need a measuring tape for each; any two kids can be compared. Sorting in Java works the same way: the algorithm (TimSort, quicksort) is built in, and *you supply the rule that compares two items*.

The caption: *"A comparator returns negative, zero or positive."* The picture shows one box: `items (unsorted)`.

### The contract

A rule that compares `a` and `b` returns an `int`:

| Result | Meaning |
|---|---|
| **negative** | `a` comes **before** `b` |
| **zero** | they're **equal** for ordering purposes |
| **positive** | `a` comes **after** `b` |

Two ways to supply it:

```java
// 1. Natural order: the class implements Comparable<T>
public record Money(long paise) implements Comparable<Money> {
    @Override public int compareTo(Money other) { return Long.compare(this.paise, other.paise); }
}
Collections.sort(listOfMoney);              // uses compareTo

// 2. An external Comparator: a rule kept separately (the type needn't be Comparable)
Comparator<Order> byTotal = (a, b) -> Long.compare(a.total(), b.total());
orders.sort(byTotal);
```

`Comparable` is **the** natural order (one per class: numbers numerically, strings lexicographically, dates chronologically). `Comparator` is **an** order: many are possible (by name, by price, by date, descending).

### Always use `Integer.compare`, not subtraction

```java
Comparator<Order> bad = (a, b) -> a.total() - b.total();        // BUG: overflow for large or opposite-sign values
Comparator<Order> ok  = (a, b) -> Integer.compare(a.total(), b.total());
```

With `a.total() = 2_000_000_000` and `b.total() = -2_000_000_000`, the subtraction overflows to a negative number, claiming `a < b`. Sorting with an inconsistent comparator can produce a wrong order, an `IllegalArgumentException: Comparison method violates its general contract!` from TimSort, or silently broken `TreeMap`s. Use `Integer.compare`, `Long.compare`, `Double.compare`, `String.compareTo`.

### The rules a comparator must obey

For all `a`, `b`, `c`:

1. **Antisymmetric:** `sign(compare(a,b)) == -sign(compare(b,a))`
2. **Transitive:** `compare(a,b) > 0` and `compare(b,c) > 0` ⇒ `compare(a,c) > 0`
3. **Consistent equality:** `compare(a,b) == 0` ⇒ `sign(compare(a,c)) == sign(compare(b,c))` for all `c`
4. **Recommended:** consistent with `equals` (otherwise `TreeSet`/`TreeMap` behave differently from `HashSet`/`HashMap`)

Violating these doesn't just give a wrong answer: sort algorithms assume them, and may throw or loop.

A classic violation: comparing floating-point values with `<`/`>` and an epsilon ("within 0.001 counts equal"): equality isn't transitive (a≈b, b≈c, but a≉c).

### The `Comparator` toolbox (Java 8+)

```java
Comparator<Order> byTotal = Comparator.comparingLong(Order::total);                  // key extractor
Comparator<Order> byName  = Comparator.comparing(Order::customerName);               // String: natural order
Comparator<Order> newest  = Comparator.comparing(Order::placedAt).reversed();        // descending
Comparator<Order> nullsLast = Comparator.comparing(Order::coupon, Comparator.nullsLast(Comparator.naturalOrder()));
Comparator<String> ci = String.CASE_INSENSITIVE_ORDER;
Comparator<String> locale = Collator.getInstance(new Locale("en", "IN"));            // linguistically correct text order
```

`comparingInt/Long/Double` avoid boxing. A key-extractor is shorter and less error-prone than writing `compare` by hand.

### Sorting APIs

```java
list.sort(byTotal);                          // in place, stable (TimSort)
Collections.sort(list);                      // natural order
Arrays.sort(array, byTotal);                 // objects: stable TimSort
Arrays.sort(intArray);                       // primitives: dual-pivot quicksort (stability irrelevant)
Arrays.parallelSort(bigArray);               // fork-join; helps for > ~1M elements
var sorted = list.stream().sorted(byTotal).toList();     // doesn't modify the source
```

### Sorting algorithms in one paragraph

- **Primitives** (`int[]`...): **dual-pivot quicksort**, O(n log n) average, in place, not stable (stability doesn't matter for plain numbers)
- **Objects:** **TimSort** (Tim Peters, 2002; used by Python too): a hybrid of merge sort and insertion sort that detects existing ascending/descending **runs** and merges them. O(n log n) worst case, **O(n) on already sorted data**, stable, uses up to n/2 extra memory

Real data is often partly sorted (logs by time, appended rows), where TimSort is dramatically faster than a generic algorithm.

### A comparison-sort lower bound

Any algorithm that sorts by comparing pairs needs **Ω(n log n)** comparisons in the worst case (there are n! orderings, each comparison halves the possibilities: log₂(n!) ≈ n log n). Only non-comparison sorts (counting sort, radix sort, bucket sort) beat it, for restricted keys such as small integers or fixed-length strings.

### Reading the diagram

One box: `items (unsorted)`. **The input is an unordered pile; the comparator is the only thing that gives it a direction.** Say what a comparator returning `a.price - b.price` would do wrong for prices of 2,000,000,000 and −2,000,000,000.

### What an interviewer will push on

*"Comparable versus Comparator?"* "Comparable defines a class's single natural ordering through `compareTo`; a Comparator is an external, interchangeable ordering, so I can sort the same objects by different keys without changing the class. I build comparators with `Comparator.comparing(...)`, `thenComparing` and `reversed`."

*"What's wrong with `(a, b) -> a.x - b.x`?"* "Integer subtraction can overflow, giving a wrong sign and violating the comparator contract, which can corrupt a sort or throw 'Comparison method violates its general contract'. I use `Integer.compare` or `Comparator.comparingInt`."

> **New words**
> - **Comparator:** an object that compares two items.
> - **Comparable:** a class's built-in natural ordering.
> - **Natural order:** the default order of a type.
> - **Key extractor:** a function giving the value to compare by.
> - **TimSort:** the stable hybrid sort used for objects.
> - **Dual-pivot quicksort:** the primitive-array sort.
> - **Run:** an already-sorted stretch within the data.
> - **Collator:** locale-aware text comparison.

### Check yourself

**1. What does a comparator returning 0 mean?**
The two items are equal for ordering; neither goes first.

**2. Which sort does `Arrays.sort(int[])` use, and why is stability irrelevant?**
Dual-pivot quicksort; equal ints are indistinguishable, so their relative order can't be observed.

## 2
### Compose: tie-breakers

The caption: *"Chain keys so the order is total and repeatable."* The picture adds `comparator (price then name)` and `sorted (stable)`.

### Why a single key isn't enough

Sort products by price:

```
tea 40, coffee 40, juice 60, water 20
```

`tea` and `coffee` tie at 40. A comparator on price alone returns 0 for them, and the sort places them in **some** order: with a *stable* sort, the order they had before; with an *unstable* sort, anything. If the incoming order varies (database rows without `ORDER BY`, a hash set), the output varies from run to run. That makes screens flicker, tests flaky, and pagination skip or duplicate items.

### Chaining with `thenComparing`

```java
Comparator<Product> order =
        Comparator.comparingInt(Product::priceRupees)             // 1. cheapest first
                  .thenComparing(Product::name)                    // 2. ties: by name A→Z
                  .thenComparing(Product::id);                     // 3. final tie-break: unique id → total order
products.sort(order);
// water 20, coffee 40, tea 40, juice 60
```

`thenComparing` is consulted only when the earlier comparators return 0. End the chain with something **unique** (an id), so the order is **total**: no two distinct items compare equal, and the result is the same on every run and every machine.

### Mixed directions

```java
Comparator<Product> order =
        Comparator.comparing(Product::category)                              // A→Z
                  .thenComparing(Product::rating, Comparator.reverseOrder())  // highest rating first within category
                  .thenComparingInt(Product::priceRupees);                    // then cheapest
```

Careful with `.reversed()` placement:

```java
Comparator.comparing(Product::category).thenComparing(Product::rating).reversed();     // reverses the WHOLE chain
```

`reversed()` applies to the comparator it is called on (the entire chain so far). To reverse only one key, pass `Comparator.reverseOrder()` as that key's comparator, as above.

### Null handling

```java
Comparator<Customer> c = Comparator.comparing(Customer::nickname,
        Comparator.nullsLast(String.CASE_INSENSITIVE_ORDER));      // customers without a nickname go last
```

Without `nullsFirst/nullsLast`, a null key throws `NullPointerException` in the middle of the sort.

### Text: it's not just `compareTo`

`String.compareTo` compares UTF-16 code units: `"Zebra" < "apple"` (uppercase letters sort before lowercase), and accented letters sort after `z`: `"é" > "z"`. For users, choose:

| Need | Use |
|---|---|
| Case-insensitive | `String.CASE_INSENSITIVE_ORDER` |
| Linguistically correct for a locale (Swedish å, German ß, Hindi/Tamil scripts) | `java.text.Collator` for that locale |
| "File10" after "File2" (natural/numeric order) | A custom comparator that parses digit runs |
| Same text in different Unicode forms ("é" as one char vs e + accent) | `Normalizer.normalize(s, NFC)` first |

Databases do this with **collations** (`ORDER BY name COLLATE "en-IN-x-icu"`): make sure application and database agree if both sort.

### Stability

A sort is **stable** if items that compare equal keep their original relative order. `List.sort`, `Collections.sort`, `Arrays.sort(Object[])` and `Stream.sorted()` on ordered streams are all stable.

Stability enables **multi-pass sorting**: sort by the secondary key first, then by the primary key; the primary sort preserves the secondary order within ties. Spreadsheet users do this ("click the Date column, then the Name column"). It's equivalent to `thenComparing` and handy when keys come from separate user actions.

### Sorting and equals/hashCode

`Collections.sort` doesn't call `equals`; `TreeSet`/`TreeMap` use **only the comparator**: two items for which it returns 0 count as duplicates, and one disappears:

```java
var set = new TreeSet<Product>(Comparator.comparingInt(Product::priceRupees));
set.add(tea40); set.add(coffee40);
set.size();         // 1: coffee was treated as a duplicate of tea!
```

The fix is the tie-breaker chain (add `name` and `id`), so the comparator distinguishes everything that `equals` distinguishes.

### Sorting records with mixed types

```java
record Employee(String dept, String name, int salary) {}
List<Employee> staff = ...;
staff.sort(Comparator.comparing(Employee::dept)
                     .thenComparing(Employee::salary, Comparator.reverseOrder())
                     .thenComparing(Employee::name));
```

Group-then-sort in streams:

```java
Map<String, List<Employee>> byDept = staff.stream().collect(
    Collectors.groupingBy(Employee::dept, TreeMap::new,
        Collectors.collectingAndThen(Collectors.toList(), l -> l.stream().sorted(bySalaryDesc).toList())));
```

### Testing a comparator

```java
@Test void orderIsTotalAndStable() {
    var items = List.of(tea40, coffee40, juice60, water20);
    var shuffled = new ArrayList<>(items);
    for (int i = 0; i < 100; i++) {
        Collections.shuffle(shuffled);
        shuffled.sort(order);
        assertEquals(List.of(water20, coffee40, tea40, juice60), shuffled);     // same result regardless of input order
    }
}
```

Property: sorting any permutation yields the identical list. If it doesn't, a tie remains. For the full contract (antisymmetry, transitivity), use a library check (Guava's `ComparatorTester`) or randomised property tests.

### Reading the diagram

Three boxes: `items (unsorted)`, `comparator (price then name)` and `sorted (stable)`. **The comparator is a chain: the second key only speaks when the first one says "equal"; the stable sorter then preserves whatever order remains.** Say what the third key (id) guarantees that the first two don't.

### What an interviewer will push on

*"How do you sort by multiple fields?"* "Chain comparators: `Comparator.comparing(a).thenComparing(b)`, with `reverseOrder()` on a single key for mixed directions and `nullsLast` for nullable fields, ending with a unique key so the order is total and repeatable."

*"What does 'stable sort' mean and why does it matter?"* "Equal items keep their original relative order. It makes results repeatable and lets me sort by several keys in successive passes. Java's object sorts are stable, while primitive-array quicksort isn't, which doesn't matter there."

> **New words**
> - **Tie-breaker:** an additional key used when earlier keys are equal.
> - **Total order:** every pair is strictly ordered; no ties.
> - **`thenComparing`:** chains a secondary comparator.
> - **Stable sort:** preserves the order of equal elements.
> - **Collation:** language-specific text ordering rules.
> - **Normalisation (NFC):** one canonical Unicode form.
> - **Head-of-line / flaky test:** a test that passes or fails nondeterministically.

### Check yourself

**1. What does `.reversed()` at the end of a comparator chain reverse?**
The entire chain built so far, not just the last key.

**2. Why can a `TreeSet` lose elements with a price-only comparator?**
Items with equal prices compare as 0, so the set treats them as duplicates.

## 3
### Cost: sort only what you need

The final lesson about sorting is knowing when *not* to. The caption: *"For the top few, a heap or the database's index is cheaper."* The picture adds `page (top N)`.

### What a full sort costs

For n elements, sorting is O(n log n) comparisons:

| n | comparisons ≈ n log₂ n | typical time (objects, comparator) |
|---|---|---|
| 1,000 | 10,000 | ~100 µs |
| 100,000 | 1.7 million | ~15–30 ms |
| 10 million | 230 million | ~3–6 s |
| 1 billion | 30 billion | minutes to hours; won't fit in memory |

Plus memory: TimSort needs up to n/2 extra references, and the data itself must be in memory.

If you only need **a few** items, sorting everything is wasteful.

### Top N without a full sort

**Need the 10 largest of 10 million items?**

```java
PriorityQueue<Order> top = new PriorityQueue<>(10, Comparator.comparingLong(Order::total));   // min-heap of size 10
for (Order o : orders) {
    if (top.size() < 10) top.offer(o);
    else if (o.total() > top.peek().total()) { top.poll(); top.offer(o); }
}
// O(n log 10) ≈ O(n); memory O(10); then sort the 10 to present them
```

Time: ~3.3 comparisons per item versus ~23 for a full sort: 7× fewer, and constant memory. With streams: `orders.stream().sorted(cmp.reversed()).limit(10)` *does* sort everything (the JDK implementation keeps a bounded buffer for `sorted().limit(n)` in some cases, but don't rely on it); prefer a heap or a collector such as `Collectors.collectingAndThen` with a bounded priority queue, or libraries (Guava's `Ordering.greatestOf`, `MinMaxPriorityQueue`).

**Need the median or k-th element?** **Quickselect** finds it in O(n) average without sorting everything.

**Need to check "is it sorted?"** O(n) scan.

**Need the minimum/maximum?** `Collections.max(list, cmp)`: O(n).

### Let the database sort: indexes and pagination

If data lives in a database, **don't** fetch a million rows to sort in Java:

```sql
SELECT id, total FROM orders WHERE customer_id = 7 ORDER BY placed_at DESC, id DESC LIMIT 20;
-- with an index on (customer_id, placed_at DESC, id DESC) this reads just 20 index entries
```

An index is a **pre-sorted** structure (a B-tree), so "the 20 latest" costs about 20 reads, not a sort of the whole table. Without a suitable index, the database must scan and sort (a "filesort"), which may spill to disk.

### Pagination: offset versus keyset

```sql
-- OFFSET paging: the database must read and discard all the skipped rows
SELECT ... ORDER BY placed_at DESC, id DESC LIMIT 20 OFFSET 100000;      -- slow for deep pages

-- Keyset (seek) paging: continue from the last row you saw
SELECT ... WHERE (placed_at, id) < (:lastPlacedAt, :lastId)
ORDER BY placed_at DESC, id DESC LIMIT 20;                                 -- fast on any page, uses the index
```

Keyset paging requires a **total, deterministic order** (the tie-breaker from step 2), or rows can be skipped or repeated between pages. The page "cursor" is the last row's sort key. This is the pagination used by large APIs (GitHub, Stripe, Slack).

### Sorting large data that doesn't fit in memory

- **External merge sort:** sort chunks that fit in memory, write them to disk as sorted **runs**, then k-way **merge** the runs with a heap. Databases, Hadoop/Spark and Unix `sort` do this
- **Distributed sorting:** range-partition by key, sort each partition on its own machine
- **Avoid sorting:** use an ordered data structure (`TreeMap`, a database index, an LSM-tree) or maintain order incrementally

### Cheaper alternatives to comparison sorting

| Situation | Better than comparison sort |
|---|---|
| Keys are small integers (0..k) | **Counting sort**, O(n + k) |
| Fixed-width keys (IDs, strings of fixed length) | **Radix sort**, O(n · d) |
| Data is nearly sorted | TimSort (already adaptive), insertion sort |
| Only need grouping, not order | A `HashMap` / `groupingBy`: O(n) |
| Need distinct values | `HashSet`: O(n) |
| Need rank/percentile queries repeatedly | A sorted structure maintained incrementally, or a sketch (t-digest, HdrHistogram) |
| Approximate top-K of a huge stream | Count-min sketch + heap |

### Sorting costs in practice: engineering notes

- **Comparison cost dominates for objects:** a comparator that calls a getter, parses a date or builds a string per comparison runs O(n log n) times. **Decorate-sort-undecorate:** precompute the key once per element:
```java
record Keyed<T>(long key, T item) {}
list.stream().map(x -> new Keyed<>(expensiveKey(x), x)).sorted(Comparator.comparingLong(Keyed::key)).map(Keyed::item).toList();
```
- **Boxed keys:** `comparing(Order::total)` boxes a `long` per comparison; `comparingLong` doesn't
- **Cache locality:** sorting an array of references to objects scattered in memory chases pointers; sorting primitive arrays (`long[]` of packed keys, or indices) is 5–10× faster
- **Parallel sort:** `Arrays.parallelSort` and parallel streams help for ≥ ~1M elements on multiple cores, hurt for small inputs
- **Don't sort inside loops:** sorting a list on every iteration (a "keep it sorted" bug) turns O(n log n) into O(n² log n); use a `PriorityQueue`, `TreeSet` or insert with binary search
- **`Collections.sort` on a `LinkedList`** copies to an array internally: fine, but use `ArrayList` anyway

### Summary table

| Goal | Tool | Cost |
|---|---|---|
| Sort everything in memory | `list.sort(cmp)` | O(n log n), stable |
| Top-K | min-heap of size K | O(n log K) |
| k-th element / median | Quickselect | O(n) average |
| Keep sorted while inserting | `TreeSet`/`TreeMap`, `PriorityQueue` | O(log n) per insert |
| Sorted pages from a database | Index + `ORDER BY ... LIMIT` + keyset | O(page size) |
| Data larger than memory | External merge sort or the database | I/O-bound |
| Small integer keys | Counting/radix sort | Linear |

### The whole answer, in one minute

> "A comparator is a rule returning negative, zero or positive; I build them with `Comparator.comparing`, chain keys with `thenComparing`, use `reverseOrder` on a single key, handle nulls explicitly, and end with a unique key so the order is total and repeatable. The sort itself is TimSort for objects, stable and adaptive, and dual-pivot quicksort for primitives. I never subtract ints in a comparator because of overflow, and I use `Collator` for human text. Sorting is O(n log n), so when I only need the top few I use a bounded heap or quickselect, and for data in a database I use an index with `ORDER BY ... LIMIT` and keyset pagination on a total order; for data bigger than memory, an external merge sort."

### Reading the diagram

Four boxes: `items (unsorted)`, `comparator (price then name)`, `sorted (stable)` and `page (top N)`. **The last box is much smaller than the first: if only a page is needed, you shouldn't pay to order the whole pile.** Say which structure keeps the best 20 of a stream of a million items in constant memory.

### What an interviewer will push on

*"How do you get the top 10 of a huge list?"* "A bounded min-heap of size 10: compare each element with the heap's minimum and replace it if larger, so it's O(n log 10) with constant memory instead of a full sort. In a database I'd rely on an index with `ORDER BY ... LIMIT`."

*"Why is OFFSET pagination a problem?"* "The database still reads and discards all the skipped rows, so deep pages get slower. Keyset pagination continues from the last seen sort key using an index, giving constant-cost pages, but it needs a total, deterministic order."

> **New words**
> - **Top-N / top-K:** the N largest or smallest items.
> - **Quickselect:** finds the k-th element in O(n) on average.
> - **External merge sort:** sorting data larger than memory using disk runs.
> - **Keyset (seek) pagination:** paging by the last row's sort key.
> - **Offset pagination:** skipping rows with `OFFSET`.
> - **Decorate-sort-undecorate:** precompute sort keys once.
> - **Counting / radix sort:** non-comparison sorts for restricted keys.
> - **Filesort:** a database sorting rows without a useful index.

### Check yourself

**1. How many items does the heap hold when finding the top 10 of 10 million?**
Ten.

**2. Why does keyset pagination need a tie-breaker in the sort order?**
Without a unique, total order, rows with equal keys can be skipped or repeated between pages.
