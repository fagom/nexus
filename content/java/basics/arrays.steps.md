## 1
### Layout: one block of memory

Picture a row of **tiffin lockers** at a railway station, numbered 0 to 9, all the same size, built side by side in a straight line. If you know locker 0 is at position 1,000 cm along the wall and each locker is 40 cm wide, you don't have to walk and count to find locker 7: it's at 1,000 + 7 × 40 = 1,280 cm. You go straight there. That is an **array**: a fixed number of same-sized slots in one unbroken block of memory.

The caption: *"Element `i` is found by arithmetic, not by searching."* The picture shows one box: `index (i)`.

### Creating arrays

```java
int[] marks = new int[5];                    // five ints, all 0
int[] scores = {72, 85, 90, 64, 58};         // literal
String[] names = new String[3];              // three slots, all null (an array of REFERENCES)
double[][] grid = new double[3][4];          // an array of 3 arrays, each of 4 doubles

int n = marks.length;                        // a field, not a method: 5
marks[0] = 10;                               // index from 0 to length-1
int last = scores[scores.length - 1];
```

Properties:

- **Fixed size.** Once created, `length` never changes. To "grow", allocate a bigger array and copy (that's what `ArrayList` does for you)
- **Same element type** for every slot
- **Zero-based indexing**: the first element is `a[0]`, the last is `a[length-1]`
- Arrays are **objects** (they live on the heap, they have a `length`, and they're passed by reference); arrays of primitives hold the values directly, arrays of objects hold references

### The address arithmetic

For `int[] a` whose data starts at address `base`, with 4 bytes per `int`:

```
address of a[i] = base + i × 4
```

One multiplication and one addition, whatever `i` is. That is **O(1)** random access: the 1,000,000th element costs the same as the 1st. Add the object header (an array has a 16-byte header including its length), and you have the real layout:

```
 header (16 B)        a[0]  a[1]  a[2]  a[3]  a[4]
┌────────────────────┬─────┬─────┬─────┬─────┬─────┐
│ class, flags, len=5│  72 │  85 │  90 │  64 │  58 │   → 16 + 5×4 = 36, padded to 40 bytes
└────────────────────┴─────┴─────┴─────┴─────┴─────┘
```

### Sizes at a glance

| Array | Memory |
|---|---|
| `byte[1_000_000]` | ~1 MB |
| `int[1_000_000]` | ~4 MB |
| `long[1_000_000]` | ~8 MB |
| `double[1_000_000]` | ~8 MB |
| `Integer[1_000_000]` | ~4–8 MB for references **plus** ~16 MB for the objects (a million `Integer` objects of 16 bytes), unless they're the cached values −128 to 127 |

Boxed numbers cost 4–6× the memory of primitives and need pointer chasing. For large numeric data, use primitive arrays.

### Operations and their costs

| Operation | Cost | Notes |
|---|---|---|
| Read/write `a[i]` | O(1) | the point of arrays |
| Search unsorted | O(n) | scan |
| Search sorted | O(log n) | `Arrays.binarySearch` |
| Insert/remove in the middle | O(n) | shift everything after it |
| Append (capacity left) | O(1) | in a manual array with a count |
| Grow | O(n) | allocate and copy; doubling gives amortised O(1) appends |
| Copy | O(n) | `Arrays.copyOf`, `System.arraycopy` (fast native memcpy) |

### The `java.util.Arrays` toolbox

```java
Arrays.toString(scores);                  // "[72, 85, 90, 64, 58]"; printing an array directly gives "[I@1b6d3586"
Arrays.sort(scores);                      // in place; dual-pivot quicksort for primitives, TimSort for objects
Arrays.fill(marks, -1);
Arrays.equals(a, b);                      // content equality; a.equals(b) is reference identity!
Arrays.deepToString(grid);                // nested arrays
int[] copy = Arrays.copyOf(scores, 10);   // padded with zeros
int[] part = Arrays.copyOfRange(scores, 1, 4);
List<String> view = Arrays.asList(names); // fixed-size list backed by the array
Arrays.stream(scores).sum();              // streams over arrays
```

Notable traps:

- `System.out.println(arr)` prints a hash-looking string, not the contents
- `arr1 == arr2` and `arr1.equals(arr2)` compare **identity**; use `Arrays.equals`
- `Arrays.asList(1, 2, 3)` returns a list you can't add to (UnsupportedOperationException)
- `List<int>` doesn't exist; use `List<Integer>` or an `int[]`

### Multi-dimensional arrays are arrays of arrays

```java
int[][] tri = new int[4][];            // 4 rows, each null for now
for (int r = 0; r < 4; r++) tri[r] = new int[r + 1];    // jagged: row lengths 1,2,3,4
```

Each row is a separate object, possibly scattered in memory. For a big matrix, a single flat `double[rows * cols]` with `a[r * cols + c]` is faster and more compact (one block, one bounds check, better caches), at the price of manual indexing.

### Arrays versus `ArrayList`

`ArrayList<T>` is an array **plus a size**, which grows automatically (about 1.5× when full). Compared with a raw array it gives you `add`, `remove`, `contains`, iteration support and generics, but stores only objects (boxed numbers). Use a raw array for **fixed-size, primitive, performance-critical** data; otherwise use a `List`.

### Reading the diagram

One box: `index (i)`. **The index is the only input to the formula; nothing about the other elements is consulted.** Say what the address of `a[3]` is for an `int[]` starting at 2,000, ignoring the header.

### What an interviewer will push on

*"Why is array access O(1)?"* "Elements are contiguous and the same size, so the address is the base plus index times element size: one multiply and add, regardless of position."

*"Array versus ArrayList?"* "An array has a fixed size, can hold primitives directly and has the least overhead. An ArrayList wraps an array with a count, grows by reallocating and copying, and offers a rich API but stores boxed objects."

> **New words**
> - **Array:** a fixed-size, contiguous sequence of same-typed slots.
> - **Index:** an element's zero-based position.
> - **Contiguous:** stored side by side without gaps.
> - **O(1) / constant time:** cost independent of size.
> - **Jagged array:** rows of different lengths.
> - **Header:** per-object bookkeeping bytes.
> - **Amortised:** averaged over many operations.

### Check yourself

**1. What is `a[1_000_000]`'s lookup cost compared to `a[0]`?**
The same: one address calculation.

**2. Why does `System.out.println(intArray)` print something like `[I@1b6d3586`?**
Arrays don't override `toString`, so you get the type code and identity hash; use `Arrays.toString`.

## 2
### Locality: neighbours come free

Contiguity gives a second, hidden benefit. The caption: *"The CPU loads a cache line at a time, so sequential access is very cheap."* The picture adds `int[] (side by side)` and `cache line (64 bytes)`: `index → int[] → cache line`.

### The memory hierarchy

A CPU is far faster than main memory (RAM). To hide that gap there are small, fast **caches** between them:

| Level | Typical size | Typical latency |
|---|---|---|
| Register | bytes | ~0.3 ns |
| L1 cache | 32–64 KB per core | ~1 ns (4 cycles) |
| L2 cache | 256 KB–2 MB per core | ~4 ns |
| L3 cache | 8–64 MB shared | ~15–40 ns |
| Main memory (RAM) | gigabytes | ~60–100 ns |
| SSD | terabytes | ~100,000 ns |

Fetching from RAM is roughly **100 times slower** than from L1. Think of a cook: spices on the counter (L1), in the kitchen cupboard (L2/L3), or at the shop two streets away (RAM). Fetch one pinch from the shop each time and you'll never finish dinner.

### Cache lines: memory moves in 64-byte blocks

When the CPU needs one byte from RAM, the hardware doesn't fetch one byte. It fetches the whole **cache line**: **64 bytes** aligned block containing it. For an `int[]`, that is **16 consecutive ints** per line.

```
a[0] a[1] a[2] ... a[15] | a[16] a[17] ... a[31] | ...
└────── one cache line ──┘ └──── next line ─────┘
```

Sequential access, `for (i...) sum += a[i]`:

- `a[0]`: miss, fetch the line (≈100 ns), now `a[0]..a[15]` are in L1
- `a[1]` … `a[15]`: **hits**, ~1 ns each
- `a[16]`: miss, next line... and the hardware **prefetcher**, noticing a sequential pattern, starts fetching the next lines *before* you ask

So about 1 miss per 16 accesses, and the prefetcher hides most of those. Summing a million ints runs at roughly **1–2 ns per element, or even less with SIMD vectorisation**.

### Contrast: pointer-chasing

A `LinkedList<Integer>` or a `List<Integer>` of boxed values scatters objects across the heap:

```
list ──▶ Node ──▶ Node ──▶ Node ...      each Node → an Integer object elsewhere
         (random addresses)
```

Each step likely lands on a different cache line, often a miss: **~100 ns per element**, and the prefetcher can't predict random addresses. For a million elements:

```
int[]            sum ≈ 1 ms       (1 ns per element)
ArrayList<Integer>  ≈ 3–8 ms       (extra pointer per element, Integer objects mostly adjacent if allocated together)
LinkedList<Integer> ≈ 20–100 ms    (pointer chasing, scattered)
```

Numbers vary by machine and heap layout, but the **ordering** is robust, and often it's 10–50× between contiguous and scattered. This is why, despite O(1) insertion in the middle, `LinkedList` is almost never the right choice in practice (Joshua Bloch, who wrote it, has said he doesn't use it).

### Row-major order: loop in memory order

Java stores a 2D array as an array of row arrays. Elements of a **row** are adjacent; consecutive rows aren't necessarily.

```java
int n = 4096;
int[][] m = new int[n][n];

// Fast: walks along each row, so consecutive accesses hit the same cache line
long sum = 0;
for (int r = 0; r < n; r++)
    for (int c = 0; c < n; c++)
        sum += m[r][c];

// Slow: walks down a column, so each access jumps to another row (a different cache line)
for (int c = 0; c < n; c++)
    for (int r = 0; r < n; r++)
        sum += m[r][c];
```

Same work, same result; the second is typically **3–10× slower** for large `n`, because every access is a cache miss. Same lesson for matrix multiplication (loop order `i-k-j` beats `i-j-k`), image processing, and DP tables: iterate in the order data is laid out.

### Array of structs versus struct of arrays

```java
class Particle { double x, y, vx, vy; }
Particle[] ps = new Particle[1_000_000];       // each Particle is a separate heap object

// "struct of arrays": hot loops over one field stay in cache
double[] xs, ys, vxs, vys;
for (int i = 0; i < n; i++) xs[i] += vxs[i];   // reads two dense arrays, perfect for prefetch and SIMD
```

This layout trade is used in games, scientific code and column stores (Parquet, ClickHouse): when you scan **one column**, you read only that column's bytes. (Project Valhalla aims to bring flat, inline value objects to Java, so arrays of small objects can be contiguous too.)

### False sharing, a related trap

Two threads writing **different variables that share one cache line** (e.g. adjacent elements of a shared `long[]`) fight over that line even though they never touch the same variable: the line ping-pongs between cores. Padding (`@Contended`, or spacing elements 8 longs apart) avoids it; it's the reason `LongAdder` pads its cells.

### Don't over-apply this

Locality tuning matters for hot loops over large data. For ordinary application code (a few hundred items per request), clarity wins; measure with a profiler or JMH before restructuring. But it explains practical advice like "prefer `ArrayList` to `LinkedList`", "use `int[]` for big numeric arrays", and "iterate rows then columns".

### Reading the diagram

Three boxes: `index (i)`, `int[] (side by side)` and `cache line (64 bytes)`. **One memory fetch lands in the cache-line box, but it serves sixteen neighbouring `int` slots in the array box.** Say how many fetches from RAM it takes to sum 1,600 ints sequentially (ignoring prefetch).

### What an interviewer will push on

*"Why is iterating an array faster than a linked list, if both are O(n)?"* "Big-O ignores memory behaviour. An array is contiguous, so each 64-byte cache line brings in 16 ints and the prefetcher predicts the next lines; a linked list's nodes are scattered, so almost every step is a cache miss costing about a hundred nanoseconds."

*"In what order should you iterate a 2D array?"* "Row by row, so consecutive accesses are adjacent in memory and share cache lines; walking column by column jumps to a different row each time and misses the cache."

> **New words**
> - **Cache / cache line:** small fast memory / the 64-byte unit it loads.
> - **Cache hit / miss:** data found / not found in the cache.
> - **Prefetcher:** hardware that loads predicted next lines early.
> - **Spatial locality:** nearby data is used together.
> - **Row-major order:** rows stored contiguously.
> - **SIMD:** one instruction operating on several values.
> - **False sharing:** threads contending for one line over separate variables.
> - **Struct of arrays:** one array per field.

### Check yourself

**1. How many `int`s fit in one 64-byte cache line?**
Sixteen (4 bytes each).

**2. Why does iterating a matrix by column run slower than by row?**
Each access jumps to a different row's memory, missing the cache, whereas row-wise access reuses each loaded line.

## 3
### Bounds: checked at run time

The third property: safety. The caption: *"An invalid index throws rather than reading other memory."* The picture adds `bounds (exception)` at the end.

### The check

```java
int[] a = new int[5];
a[5] = 1;      // ArrayIndexOutOfBoundsException: Index 5 out of bounds for length 5
a[-1];         // same exception
```

On every array access the JVM checks `0 <= index < length`. If not, it throws **`ArrayIndexOutOfBoundsException`** (a subclass of `IndexOutOfBoundsException`). Compare C:

```c
int a[5];
a[5] = 1;       // undefined behaviour: overwrites whatever lives next to the array
```

In C that silent overwrite is a **buffer overflow**, the root cause of countless security vulnerabilities (Heartbleed, 2014, was a missing bounds check in a memcpy-like read). Java's design makes that class of attack impossible in ordinary code: the worst outcome is a clean exception with a stack trace.

### Is the check expensive?

A compare and a branch per access, and the JIT removes many of them: in `for (int i = 0; i < a.length; i++) sum += a[i];` the compiler proves `i` is in range and **eliminates the check** (bounds-check elimination), often vectorising the loop. When the index is unpredictable, the branch is well predicted (almost always fine), so the cost is small, usually well under 10%. The safety is worth it.

### Off-by-one: the common cause

```java
for (int i = 0; i <= a.length; i++)   // BUG: <= runs i == length
    sum += a[i];                       // throws on the last iteration
```

Typical causes:

- `<=` instead of `<` in a loop
- Using `length` instead of `length - 1` for the last element
- `substring(0, s.length() + 1)`
- Computing `mid + 1` or `hi - 1` incorrectly in binary search
- Negative results from `%` or hash codes: `a[hash % n]` with a negative `hash` gives a negative index (use `Math.floorMod(hash, n)`)
- Empty arrays: `a[0]` when `a.length == 0`
- Reading `a[i + 1]` at the last index (windowed loops, "compare with next")

Habits that prevent them:

- Prefer the enhanced `for` (`for (int x : a)`), which has no index to get wrong
- Use `IntStream.range(0, n)` or `Arrays` utilities for ranges
- Treat ranges as **half-open** `[start, end)`: length = end − start, and adjacent ranges meet without overlap (this is how `substring`, `copyOfRange` and `subList` work)
- State loop invariants in comments for tricky loops; test edge cases (length 0, 1, 2)

### Other array exceptions

| Exception | Cause |
|---|---|
| `ArrayIndexOutOfBoundsException` | Index outside `[0, length)` |
| `NegativeArraySizeException` | `new int[-1]` |
| `NullPointerException` | Using an array reference that is `null` (an `int[]` field defaults to `null`, not empty) |
| `ArrayStoreException` | Storing a wrong type into an array whose runtime type is narrower (see below) |
| `OutOfMemoryError: Requested array size exceeds VM limit` | Arrays max out near `Integer.MAX_VALUE` elements (~2.1 billion) |

### Array covariance: a hole in the type system

```java
Object[] objs = new String[3];       // allowed: arrays are covariant
objs[0] = Integer.valueOf(1);        // compiles; throws ArrayStoreException at run time
```

Arrays of a subtype are treated as arrays of the supertype, so the compiler lets this through and the **JVM checks every store** at run time. Generics (`List<String>` vs `List<Object>`) are **invariant**, and so catch this at compile time. This is one reason prefer generic collections to arrays of objects, and why creating generic arrays (`new T[n]`) isn't allowed.

### Sharing and aliasing

An array is an object, so assignment copies the reference:

```java
int[] a = {1, 2, 3};
int[] b = a;          // same array
b[0] = 99;            // a[0] is 99 too
int[] c = a.clone();  // or Arrays.copyOf(a, a.length): independent shallow copy
```

For **arrays of objects** `clone()` is shallow: the copy holds the same objects. And when a class stores an array passed to its constructor or returns its internal array from a getter, outsiders can change its state; copy in and copy out (the defensive-copy rule).

```java
class Scores {
    private final int[] values;
    Scores(int[] values) { this.values = values.clone(); }       // copy in
    int[] values() { return values.clone(); }                    // copy out
}
```

Also remember: `final int[] a` means the *variable* can't be reassigned; the elements can still change.

### Safe patterns for index work

```java
// clamp an index
int idx = Math.max(0, Math.min(i, a.length - 1));

// safe checked access with a helpful message
Objects.checkIndex(i, a.length);       // throws IndexOutOfBoundsException: Index 7 out of bounds for length 5

// wrap-around (ring buffer)
int next = (head + 1) % capacity;
```

### Testing the edges

When writing code over arrays, always test: empty array, one element, two elements, the first and last index, duplicate values, the maximum size you support, and `null`. Most array bugs live at the borders.

### The whole answer, in one minute

> "An array is a fixed-size contiguous block of same-typed slots, so element `i` is found by base plus `i` times the element size: constant time, with no searching. Contiguity also makes it cache-friendly: the CPU loads a 64-byte line at a time, so sequential access hits the cache and the prefetcher, which is why arrays and `ArrayList` beat linked structures and why 2D loops should follow memory order. Access is bounds-checked at run time, so a bad index throws `ArrayIndexOutOfBoundsException` instead of corrupting memory, and the JIT removes many checks in simple loops. The usual bugs are off-by-one loop conditions, negative indexes from `%` or hash codes, and aliasing, since arrays are objects and assignment shares them, so I copy defensively and prefer the enhanced `for`."

### Reading the diagram

The chain ends in `bounds (exception)`: `index → int[] → cache line → bounds`. **The exception box is the safety net at the end: an index that fails the range check ends the journey there instead of reaching the memory.** Say which index values `a[i]` accepts for an array of length 5.

### What an interviewer will push on

*"What happens when you read past the end of an array in Java versus C?"* "In Java the JVM checks the index against the length and throws `ArrayIndexOutOfBoundsException`, so memory outside the array is never read or written. In C it's undefined behaviour, which can silently corrupt neighbouring data or leak memory, the basis of buffer-overflow exploits."

*"How do you avoid off-by-one errors?"* "Prefer enhanced for loops and stream ranges that have no index, think in half-open ranges, and test the boundary cases: empty, one and two elements, first and last index."

> **New words**
> - **Bounds check:** testing that an index is within range.
> - **`ArrayIndexOutOfBoundsException`:** thrown for an invalid index.
> - **Buffer overflow:** writing past a buffer's end (C-style bug).
> - **Bounds-check elimination:** the JIT removing provably safe checks.
> - **Off-by-one error:** a loop or index wrong by exactly one.
> - **Half-open range:** includes the start, excludes the end.
> - **Covariance:** treating `String[]` as an `Object[]`.
> - **`clone()`:** makes a shallow copy.

### Check yourself

**1. Which valid indexes does an array of length 5 accept?**
0 through 4.

**2. What is the problem with `a[hash % n]` and how do you fix it?**
`%` can return a negative number when `hash` is negative, giving an invalid index; use `Math.floorMod(hash, n)`.
