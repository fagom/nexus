## 1
### Hash: key to number

Think of a **cloakroom at a wedding hall** with 16 numbered racks. You hand in your coat; the attendant doesn't search the racks. They apply a rule to your name (add up the letters, take the remainder after dividing by 16) and hang the coat on that rack. When you return, the same rule sends them straight to the same rack. A **`HashMap`** is that cloakroom: a rule that turns a key into a rack number, so finding anything takes one step instead of a search.

The caption: *"`hashCode` is mixed and masked to a bucket index."* The picture shows one box: `key (order-7)`.

### The structure

A `HashMap<K, V>` holds an array called **`table`**, whose slots are **buckets**. Each entry is a small node:

```java
static class Node<K,V> {
    final int hash;        // the key's (spread) hash, cached
    final K key;
    V value;
    Node<K,V> next;        // next entry in the same bucket
}
```

```
table (capacity 16)
 [0]  → null
 [1]  → null
 [2]  → null
 [3]  → Node(order-7 → 4,500) → Node(order-91 → 120)       ← a bucket holding two entries
 [4]  → null
 ...
 [15] → Node(order-22 → 980)
```

### From key to bucket

Step by step for `map.get("order-7")`:

1. **`hashCode()`:** `"order-7".hashCode()` returns some 32-bit `int`, say `0x6F2A91C3`
2. **Spread:** `h ^ (h >>> 16)` mixes the high 16 bits into the low 16, because only the **low bits** will be used, and many hash functions vary mostly in the high bits
3. **Mask:** `index = hash & (table.length - 1)`. With a power-of-two length, `& (n-1)` is the same as `% n` but faster. For length 16, `& 15` keeps the low 4 bits: a number from 0 to 15
4. **Search the bucket:** walk the chain comparing stored hash, then `==`, then `equals`
5. **Result:** return the value or `null`

```
"order-7".hashCode() = 1,865,419,203   →  spread  →  & 15  =  3   → bucket 3
```

Why a power of two? The mask trick, and cheap doubling (see "Resize"). The consequence: the table length is always 16, 32, 64, … and with only the low bits used, the **spread** step matters; early Java versions had a weak one, and attackers could craft keys that all collide (hash flooding, see step 2).

### The cost of get and put

Average-case work per lookup: compute one hash, one index, scan a bucket of expected length ≤ 0.75 → **O(1)**. This is the property that makes maps the workhorse of Java services: caches, indexes, group-bys, de-duplication, counting, joins.

### Using a map well

```java
Map<String, Order> byId = new HashMap<>();
byId.put("order-7", order);                           // insert or replace; returns the previous value or null
Order o = byId.get("order-7");                        // null if absent
byId.getOrDefault("order-8", Order.EMPTY);
byId.containsKey("order-7");
byId.remove("order-7");

// Atomic-looking compound operations (single hash computation, no check-then-act in your code)
byId.putIfAbsent(id, order);
byId.computeIfAbsent(userId, id -> loadUser(id));                  // build on first use
byId.merge(word, 1, Integer::sum);                                  // counting: if absent put 1, else add
byId.compute(key, (k, old) -> old == null ? 1 : old + 1);

for (Map.Entry<String, Order> e : byId.entrySet()) { ... }          // iterate entries (best when you need both)
byId.forEach((k, v) -> ...);
```

Counting words with `merge`:

```java
Map<String, Integer> counts = new HashMap<>();
for (String w : words) counts.merge(w, 1, Integer::sum);
```

### Rules for keys (recap)

- **Immutable** keys with consistent `equals`/`hashCode` (previous lesson)
- A `null` key is allowed in `HashMap` (hash 0, bucket 0); not in `ConcurrentHashMap` or `Map.of`
- `Map.of(...)` and `Map.copyOf(...)` are immutable and reject nulls; their iteration order is deliberately unspecified and varies between JVM runs

### Iteration order

`HashMap` iterates in **bucket order**, essentially arbitrary and may change after a resize. Never depend on it. If order matters:

| Need | Use |
|---|---|
| Insertion order | `LinkedHashMap` (a hash map plus a doubly-linked list of entries) |
| Access order, for an LRU cache | `LinkedHashMap(16, 0.75f, true)` + override `removeEldestEntry` |
| Sorted by key | `TreeMap` |
| Enum keys | `EnumMap` |

### Memory per entry

An entry costs: the `Node` (header 12 + hash 4 + three references 12 = ~32 bytes), plus the key object and value object (and boxed numbers if used), plus the table slot (4–8 bytes, with load factor adding ~33% spare slots). Roughly **48–80 bytes of overhead per entry** beyond the data. A map of 10 million `Integer → Integer` is ~1 GB, not the 80 MB the raw numbers suggest. For huge maps of primitives, use a specialised library (fastutil `Int2IntOpenHashMap`) or a database.

### Reading the diagram

One box: `key (order-7)`. **The only input is the key itself; the table's length is the other half of the formula, taken by the mask in the next box.** Say which two operations turn the key's `hashCode` into a number between 0 and 15.

### What an interviewer will push on

*"How does HashMap find a key?"* "It calls `hashCode`, spreads the high bits into the low bits, masks with table length minus one to get a bucket index, then walks that bucket comparing hash and `equals`. With a good hash and a load factor under 0.75, buckets stay tiny, so lookups are O(1) on average."

*"Why is the table length a power of two?"* "So the index can be computed with a bitmask, `hash & (n-1)`, instead of a modulo, and so that doubling the table splits each bucket cleanly into two."

> **New words**
> - **Table:** the array of buckets inside a `HashMap`.
> - **Bucket:** one slot, holding a chain or tree of entries.
> - **Node:** one entry (hash, key, value, next).
> - **Spread / mixing:** XOR-ing high bits into low bits.
> - **Mask:** `hash & (n-1)`, extracting the low bits.
> - **`LinkedHashMap`:** a `HashMap` that also remembers order.
> - **`computeIfAbsent` / `merge`:** compound map updates.

### Check yourself

**1. Which bits of the hash determine the bucket for a table of length 16?**
The lowest four bits, after the high bits have been XOR-ed into them.

**2. Why shouldn't you rely on `HashMap` iteration order?**
It follows bucket positions, which are effectively arbitrary and change when the table resizes.

## 2
### Collide: same bucket

Two keys, one rack. The caption: *"Entries share a chain, or a tree when it grows long."* The picture adds `hash (spread bits)` and `bucket 3 (chain)`: `key → hash → bucket`.

### Collisions are normal

With 16 buckets and 12 keys, the chance that some two share a bucket is high (the **birthday paradox**: with just 5 keys in 16 buckets, the chance of at least one collision is already ≈ 48%; with 23 people among 365 days it's 50%). So collisions aren't failures; `HashMap` is built to handle them.

### Separate chaining

Each bucket holds a **linked list** (chain) of entries:

```
bucket 3:  [hash=A3, "order-7", 4500]  →  [hash=B3, "order-91", 120]  →  null
```

Lookup in a chain: for each node, compare `hash` first (a cheap int compare that rejects most mismatches), then `key == k || key.equals(k)`. Insert: append to the chain's tail (Java 8+; older versions inserted at the head, which led to an infinite-loop bug in concurrent resizes).

If hash codes are decent and the table isn't too full, chains average < 1 node. Expected cost stays O(1).

### When chains get long: treeification

If many keys land in one bucket (poor hash code, or an attacker crafting colliding keys), a chain of n nodes costs O(n) per lookup. Since **Java 8**, a bucket with **8 or more** nodes (and a table of at least 64 slots) is converted into a **red-black tree**, ordered by hash (and by `compareTo` when keys are `Comparable`), giving **O(log n)** worst-case. It converts back to a list when it shrinks below 6.

```
chain length  <  8        →  linked list   (O(chain))
chain length  >= 8, table >= 64  →  balanced tree  (O(log n))
```

If the table has fewer than 64 buckets and a chain reaches 8, the map **resizes** instead (hoping to spread keys better).

Takeaways:

- The tree protects against a **denial-of-service** technique called **hash flooding**: sending thousands of keys (e.g. request parameters or JSON field names) that all hash to the same bucket to turn O(1) into O(n²) work. (Real incidents hit PHP, Java, Python, Ruby servers in 2011; mitigations include treeification, randomised hashing, and limits on parameter counts.)
- Trees only work well if keys are `Comparable`; otherwise ordering ties fall back on identity hash, which is slower to search
- Good `hashCode` implementations make this a non-issue in everyday use

### Quality of the hash matters

Compare two `hashCode` implementations for a 2-field key `(x, y)`:

```java
// poor: x + y collides for (1,2), (2,1), (0,3), (3,0) ...
public int hashCode() { return x + y; }

// better: combine with a multiplier
public int hashCode() { return 31 * x + y; }       // or Objects.hash(x, y)
```

For grid coordinates `0 ≤ x,y < 1000`, `x + y` takes only 2,000 distinct values for 1,000,000 keys: about 500 keys per distinct hash: terrible. `31 * x + y` gives about 32,000 distinct values; Java's `Objects.hash(x, y)` (which is `31*(31*1 + x) + y`) behaves similarly; a better mixer (like `x * 0x9E3779B1 ^ y`) helps further. Test hash quality by counting distinct hashes and bucket occupancy on realistic data.

A specific famous case: **`String.hashCode`** for `"Aa"` and `"BB"` are equal (2112): an attacker can build 2ⁿ colliding strings by concatenating those blocks.

### Other collision strategies (for comparison)

| Strategy | Idea | Used by |
|---|---|---|
| **Separate chaining** | Each bucket holds a list/tree | Java `HashMap`, C++ `unordered_map`, Go maps (buckets of 8) |
| **Open addressing, linear probing** | On collision, try the next slot, then the next | Python `dict` (a variant), Rust's `hashbrown`/SwissTable, fastutil |
| **Cuckoo hashing** | Two hash functions, evict and move | Some network hardware |
| **Perfect hashing** | A collision-free function for a static key set | Compilers (keyword lookup) |

Open addressing is more cache-friendly (no node objects) but degrades when nearly full; chaining tolerates higher load factors.

### Concurrency: HashMap is not thread-safe

Two threads writing to a plain `HashMap` can lose entries, corrupt the structure, or (in Java 7) spin forever in an infinite loop during resize (a famous production bug). Use:

| Option | Behaviour |
|---|---|
| `ConcurrentHashMap` | Lock-free reads; fine-grained writes (CAS on empty bins, a lock on the head node of a bin); the default choice. No null keys/values; `computeIfAbsent`, `merge` are atomic per key |
| `Collections.synchronizedMap` | One lock around every call; iteration still needs manual locking |
| Immutable map | `Map.copyOf(...)` for read-only data shared safely |
| Confinement | Keep a map owned by one thread |

Avoid check-then-act on any map: `if (!m.containsKey(k)) m.put(k, v)` is a race under concurrency; use `putIfAbsent`/`computeIfAbsent`.

Note a trap: **recursive `computeIfAbsent`** (the mapping function modifies the same map) throws `ConcurrentModificationException` in `HashMap` (Java 9+) and can deadlock in `ConcurrentHashMap`.

### Typical collision-related bugs

| Bug | Symptom |
|---|---|
| `hashCode` returns a constant, or depends on few fields | Map degrades to O(n); CPU pinned in `HashMap.getNode` |
| Mutable key changed after insert | Entry unfindable (previous lesson) |
| `equals` without `hashCode` | `get` returns null for equal keys |
| Inconsistent `equals`/`hashCode` across subclasses | Intermittent misses |
| Keys with identical hashes by design (e.g. `Double` NaN variants, `-0.0` vs `0.0`) | Surprising equality semantics |
| Unbounded user-supplied keys | Memory growth, hash flooding |

### Spotting a hot, degenerate map in production

A profile (JFR, async-profiler, or a few `jstack` dumps) with most time in `HashMap.getNode` / `TreeNode.find` is the sign. Look at the key class's `hashCode`. Log the bucket distribution in a test (reflection on `table`, or count distinct hashes of a sample).

### Reading the diagram

Three boxes: `key (order-7)`, `hash (spread bits)` and `bucket 3 (chain)`. **The arrow from hash to bucket can land two keys in the same box: the chain is the list that lives inside that last box.** Say what happens inside bucket 3 when the map receives its ninth colliding key and the table has 64 slots.

### What an interviewer will push on

*"How does HashMap handle collisions?"* "With separate chaining: entries in the same bucket form a linked list, and since Java 8 a chain of eight or more entries in a table of at least 64 buckets becomes a red-black tree, making the worst case O(log n). Lookups compare the cached hash first, then `equals`."

*"What is a hash flooding attack?"* "An attacker sends many keys engineered to land in the same bucket, so each lookup degrades from O(1) to O(n). Treeification, randomised or stronger hashing and limits on the number of keys per request mitigate it."

> **New words**
> - **Collision:** two keys mapped to one bucket.
> - **Separate chaining:** a list per bucket.
> - **Open addressing:** probing other slots on collision.
> - **Treeification:** converting a long chain to a balanced tree.
> - **Hash flooding:** denial of service via colliding keys.
> - **Birthday paradox:** collisions appear sooner than intuition suggests.
> - **`ConcurrentHashMap`:** the thread-safe, scalable map.

### Check yourself

**1. At what chain length does Java's `HashMap` convert a bucket to a tree?**
Eight nodes (and only when the table has at least 64 buckets; otherwise it resizes).

**2. Why is `x + y` a poor `hashCode` for grid coordinates?**
Many different points share the same sum, so huge numbers of keys collide.

## 3
### Resize: occasional pause

The table can't stay at 16 buckets forever. The caption: *"Past the threshold the table doubles and entries are redistributed."* The picture's last box: `resize (double at 75%)`.

### Load factor and threshold

Two parameters control growth:

- **Initial capacity:** 16 buckets (allocated lazily on the first `put`)
- **Load factor:** 0.75: the map resizes when **size > capacity × load factor**

```
capacity 16 → threshold 12    : the 13th entry triggers a resize to 32 (threshold 24)
capacity 32 → threshold 24    : the 25th entry triggers 64 (threshold 48)
capacity 64 → threshold 48 → 128 (96) → 256 (192) → ...
```

Why 0.75? It's a compromise. A low factor (0.5) wastes memory but has shorter chains; a high factor (1.0+) saves memory but lengthens chains and slows lookups. At 0.75 the expected chain length stays around 0.5–1 comparison per lookup, and the `Poisson` model puts the chance of a bucket having 8 entries at about 6 in 100 million.

### What a resize does

1. Allocate a new array of **double** the capacity
2. **Redistribute** every entry: each entry's new index is `hash & (newCap - 1)`. Because the capacity doubles, the new mask has **one more bit**, so each entry either stays at index `i` or moves to `i + oldCap`, decided by that one bit. Java's implementation splits each bucket's chain into a "low" and "high" list in one pass, preserving order (no re-hashing needed since the hash is stored in the node)
3. Discard the old table

```
old capacity 16, entry with hash bits ...0 1011  (index 11 = 1011)
new capacity 32, mask has 5 bits:
   hash ...0 1011 → index 01011 = 11      (stays)
   hash ...1 1011 → index 11011 = 27      (moves to 11 + 16)
```

Cost: **O(n)**, touching every entry. Over many inserts it's **amortised O(1)** (the same doubling argument as `ArrayList`: total rehash work ≈ 2n).

### The pause, and when it hurts

A resize of a map with 20 million entries touches 20 million nodes (cache-unfriendly, pointer-chasing): it can take **hundreds of milliseconds to seconds**, during which the map's writer is blocked, and in a plain `HashMap` any concurrent access is unsafe anyway. In a service, that pause shows up as a latency spike on whichever request triggered it. (`ConcurrentHashMap` resizes **cooperatively**, letting other writing threads help transfer bins.)

### Pre-sizing

If you know how many entries you'll insert, size the map once:

```java
int expected = 1_000_000;
var map = new HashMap<String, Order>((int) (expected / 0.75f) + 1);     // no resizes during the load
```

Java 19 added the helper: `HashMap.newHashMap(expected)` (and `HashSet.newHashSet`, `LinkedHashMap.newLinkedHashMap`), which does the division for you. A common mistake is `new HashMap<>(expected)`, which gives a table of the next power of two ≥ `expected` but then **still resizes** when `expected` entries exceed 75% of that. For `expected = 1,000,000`: capacity 1,048,576 (a power of two), threshold 786,432: it resizes at 786k and again later, ending up at 2,097,152.

Overhead of an oversized table: just empty slots (4–8 bytes each); cheaper than repeated resizes for big maps.

### Capacity never shrinks

Removing entries doesn't shrink the table. A map that once held 10 million entries and now holds 100 still has a 16-million-slot array (64–128 MB). Long-lived caches that spike should be rebuilt (`new HashMap<>(old)`) or bounded properly.

### Memory model recap

| Part | Approximate size |
|---|---|
| Table slot | 4 bytes (compressed oops) or 8 |
| Node | 32 bytes |
| Key, value objects | Depends |
| Spare slots (load factor) | ~25–50% of the table |

For a map of 1,000,000 `String → Integer` entries with 20-char keys: nodes 32 MB + Integers ~16 MB + String objects (40 + byte array 40) ~80 MB + table 8 MB ≈ **~140 MB**. People are routinely surprised.

### Bounding maps used as caches

An unbounded `HashMap` used as a cache is a **memory leak** waiting for enough distinct keys. Options:

| Need | Use |
|---|---|
| LRU eviction | `LinkedHashMap` with `removeEldestEntry` (not thread-safe) |
| Size/time bounds, concurrency, statistics | **Caffeine** (the standard high-performance Java cache) |
| References cleared under memory pressure | `WeakHashMap` (keys weakly held; semantics subtle), soft references (discouraged) |
| Shared across instances | Redis / Memcached |

```java
Cache<String, User> cache = Caffeine.newBuilder().maximumSize(10_000).expireAfterWrite(Duration.ofMinutes(5)).build();
```

### Choosing among map types

| Map | Ordering | Thread-safe | Typical use |
|---|---|---|---|
| `HashMap` | None | No | Default |
| `LinkedHashMap` | Insertion/access | No | LRU, stable output |
| `TreeMap` | Sorted by key | No | Range queries, ordered iteration |
| `ConcurrentHashMap` | None | Yes | Shared state across threads |
| `EnumMap` | Enum order | No | Enum keys |
| `IdentityHashMap` | None | No | Compare keys by `==` (graph traversal, serialisation) |
| `WeakHashMap` | None | No | Metadata keyed to objects without preventing GC |
| `Map.of / Map.copyOf` | Unspecified | Immutable | Constants |

### Diagnosing map problems quickly

1. **High CPU in `HashMap.getNode`:** bad `hashCode` or enormous collisions
2. **Periodic latency spikes after growth phases:** resizes; pre-size or use incremental structures
3. **Heap growing steadily:** unbounded keys; look at a heap histogram (`jcmd GC.class_histogram`) for `HashMap$Node` counts
4. **Keys "disappearing":** mutated keys or equals/hashCode mismatch
5. **Weird iteration order after a change:** it's not specified; stop relying on it
6. **`ConcurrentModificationException`:** modification during iteration; use `entrySet().removeIf(...)` or iterator removal

### The whole answer, in one minute

> "A `HashMap` is an array of buckets. A key's `hashCode` has its high bits mixed into the low bits and is masked with the table length minus one to pick a bucket, and the bucket's entries are scanned using the stored hash and `equals`. Collisions are normal: entries share a chain, which becomes a red-black tree if it reaches eight in a large table, bounding the worst case and defending against hash flooding. When the entry count passes 75% of capacity, the table doubles and entries move to either their old index or the old index plus the old capacity, an O(n) pause that amortises to O(1) per insert, so for big maps I pre-size. Keys must be immutable with consistent `equals` and `hashCode`; it's not thread-safe, so I use `ConcurrentHashMap` and its atomic compound operations for shared state, and I bound maps used as caches."

### Reading the diagram

Four boxes: `key (order-7)`, `hash (spread bits)`, `bucket 3 (chain)` and `resize (double at 75%)`. **The resize box sits after the bucket: it's what happens to all the buckets together when there are too many entries for the table.** Say how many entries a table of capacity 64 holds before the next resize.

### What an interviewer will push on

*"What happens when a HashMap resizes?"* "When size exceeds capacity times 0.75 it allocates a table twice as large and redistributes the entries; each entry either keeps its index or moves up by the old capacity, depending on one hash bit. It's O(n) but amortised O(1) per insertion, and it can cause a latency spike, so I pre-size large maps."

*"How would you create a HashMap for a million entries without resizing?"* "Divide the expected count by the load factor, 0.75, round up, and pass that as the initial capacity, or use `HashMap.newHashMap(n)` in Java 19+."

> **New words**
> - **Load factor:** the fill ratio that triggers a resize (0.75).
> - **Threshold:** capacity × load factor.
> - **Rehash / redistribute:** moving entries to the new table.
> - **Pre-sizing:** choosing initial capacity from the expected count.
> - **Caffeine:** a high-performance Java caching library.
> - **LRU:** least recently used eviction.
> - **Cooperative resize:** several threads helping move entries.

### Check yourself

**1. At what size does a default `HashMap` (capacity 16) resize?**
When the 13th entry is added (size exceeds 12).

**2. When capacity doubles from 16 to 32, where does an entry at index 11 go?**
Either index 11 or index 27, depending on the newly used hash bit.
