## 1
### Hash: pick the bucket

Think of a **post office sorting a lakh letters by PIN code**. Nobody reads every letter to find the ones for Pune. A clerk looks at the first three digits (411…) and drops the letter into the pigeonhole for Pune. To find all Pune letters later, you open one pigeonhole instead of searching the whole hall. The PIN code prefix is a **hash**: a cheap number computed from the item that tells you *which pigeonhole to look in*.

A `HashMap` or `HashSet` works the same way, which is why `get` and `contains` take roughly constant time even with millions of entries. The caption: *"The hash code narrows the search to a few candidates."* The picture shows one box: `key (object)`.

### hashCode: the sorting number

Every Java object has a method `int hashCode()`. A map uses it like this:

```java
int h = key.hashCode();
int bucketIndex = (h ^ (h >>> 16)) & (table.length - 1);     // spread the bits, then mask to the table size
```

`HashMap` keeps an array of **buckets** (default 16, doubling when it gets 75% full). The key's hash picks one bucket, and only that bucket needs searching.

```
table (16 buckets)
[0] → null
[1] → (key "tea") → (key "pen")        ← a chain: two keys landed in bucket 1
[2] → (key "ink")
...
```

### What makes a good hash

A hash function should be:

1. **Deterministic:** same object, same number, every time (during one run)
2. **Consistent with `equals`:** if `a.equals(b)` then `a.hashCode() == b.hashCode()` (the rule that matters most; next step)
3. **Well spread:** different objects should land in different buckets as evenly as possible
4. **Cheap to compute**

The default `Object.hashCode()` derives from the object's identity (roughly its memory-address identity), so by default two distinct-but-equal-looking objects get different hashes.

`String.hashCode()` is a classic polynomial: `s[0]*31^(n-1) + s[1]*31^(n-2) + ... + s[n-1]`, e.g. `"ab".hashCode() = 'a'*31 + 'b' = 97*31 + 98 = 3105`. It's cached inside the string after first use.

### Why a few candidates, not one?

Many keys exist but only 16 buckets (or a million). Two different keys can share a bucket: a **collision**. This is unavoidable (the pigeonhole principle), and it's why the *second* step exists: after the hash finds the bucket, `equals` picks the right entry among its few residents.

```
Expected chain length ≈ load factor (entries ÷ buckets) ≤ 0.75
→ about 1 comparison on average → O(1) lookup
```

If the hash function is terrible (say it returns `42` always), **all entries land in one bucket**, and the map degenerates into a linked list: O(n) lookups. Since Java 8, a bucket with more than 8 entries converts to a balanced **tree** (red-black), capping the worst case at O(log n) for keys that are `Comparable`.

```java
// A deliberately terrible hash
@Override public int hashCode() { return 42; }          // legal, but all keys collide
```

### Writing a good `hashCode`

Don't write it by hand if you can avoid it:

```java
record Point(int x, int y) {}            // equals and hashCode generated correctly

@Override public int hashCode() { return Objects.hash(owner, id); }   // classic classes
```

Or let the IDE generate it (always from the **same fields as `equals`**). The traditional manual recipe: start with a prime, `result = 31 * result + fieldHash` per field. `Objects.hash(...)` allocates an array each call, fine for most code, avoided in extremely hot paths.

### Not just for maps

Hashing underlies `HashSet`, `HashMap`, `ConcurrentHashMap`, `Collectors.groupingBy` and `distinct()`, caches, deduplication, `Objects.hash`. Outside Java: database hash indexes, consistent hashing in distributed systems, Bloom filters, load balancers (hash the user id to pick a server), checksums. The pigeonhole idea recurs everywhere.

### Hash codes are not unique ids, nor stable across runs

- Two different objects **can and do** have the same hash code
- Don't persist hash codes or use them as database keys or security tokens
- `String.hashCode` is stable (specified), but `Object.hashCode` and anything built on it (including `Set.of` and `Map.of` iteration order, which are randomised per JVM run on purpose) can differ between runs: never depend on iteration order of hash-based collections

### Reading the diagram

One box: `key (object)`. **Everything starts with the key: its hash code is the first thing the map asks for, long before it compares anything.** Say which of the four properties above would break if two equal strings produced different hash codes.

### What an interviewer will push on

*"How does a HashMap work?"* "An array of buckets. For a key it computes `hashCode`, spreads the bits and masks to pick a bucket, then searches that bucket, a short chain or, since Java 8, a tree if long, using `equals`. With a good hash and a load factor under 0.75 that's O(1) on average, and the table doubles as it fills."

*"What makes a good hash function?"* "It's deterministic, consistent with equals, spreads keys evenly and is cheap. A constant hash is legal but collapses the map into one bucket."

> **New words**
> - **Hash code:** an `int` computed from an object.
> - **Bucket:** one slot of the hash table.
> - **Collision:** two keys in the same bucket.
> - **Load factor:** entries divided by buckets.
> - **Chain:** the list of entries within a bucket.
> - **Pigeonhole principle:** more items than slots forces sharing.
> - **Red-black tree:** a balanced tree used for large buckets.

### Check yourself

**1. What does the hash code decide in a `HashMap` lookup?**
Which bucket to search; it narrows the search to a few candidates.

**2. Why can two different keys share a bucket?**
There are far more possible keys than buckets, so collisions are unavoidable.

## 2
### Compare: confirm with equals

The caption: *"`equals` decides which candidate, if any, is the key."* The picture adds `hashCode (bucket)` and `bucket (candidates)`: `key → hashCode → bucket`.

### The two-step lookup

```java
Map<Account, String> notes = new HashMap<>();
notes.put(new Account(7, "asha"), "VIP");
notes.get(new Account(7, "asha"));          // we want "VIP": a different object with the same content
```

What `get` does:

1. `hashCode()` of the probe key → bucket number
2. In that bucket, for each entry: first compare the stored **hash** (cheap int comparison), then `==` (same reference?), then `equals(...)`
3. First match wins: return its value. No match: `null`

```
probe key ──hashCode──▶ bucket 5 ──▶ entry A (hash differs, skip)
                                 └─▶ entry B (hash same → equals? yes) → return B's value
```

**`equals` is the final judge.** The hash only suggests where to look.

### The equals/hashCode contract

From the `Object` Javadoc, in plain words:

1. **Consistent:** repeated calls give the same answers while nothing changes
2. **If `a.equals(b)` then `a.hashCode() == b.hashCode()`**: equal objects *must* have equal hash codes
3. The reverse need not hold (equal hashes with unequal objects are collisions)

And `equals` itself must be:

- **Reflexive:** `a.equals(a)`
- **Symmetric:** `a.equals(b)` ⇔ `b.equals(a)`
- **Transitive:** `a=b` and `b=c` ⇒ `a=c`
- **Non-null:** `a.equals(null)` is `false`, never an exception

### What breaks if you only override equals

```java
class Account {
    final long id; final String owner;
    Account(long id, String owner) { this.id = id; this.owner = owner; }
    @Override public boolean equals(Object o) {
        return o instanceof Account a && id == a.id && owner.equals(a.owner);
    }
    // hashCode NOT overridden: uses identity hash
}

var m = new HashMap<Account, String>();
m.put(new Account(7, "asha"), "VIP");
m.get(new Account(7, "asha"));          // null!  (probably)
```

The probe object has a different identity hash, so it is looked up in the **wrong bucket**; `equals` is never even asked. `contains` on a `HashSet` returns false for an element that "is" in it. This bug is infuriating because it *sometimes* works (when two hashes happen to land in the same bucket). The fix is mechanical: **override both, together, from the same fields.**

### Writing a correct `equals`

```java
@Override
public boolean equals(Object o) {
    if (this == o) return true;                               // quick path, reflexive
    if (!(o instanceof Account other)) return false;          // handles null and wrong type
    return id == other.id && Objects.equals(owner, other.owner);
}

@Override
public int hashCode() { return Objects.hash(id, owner); }     // same fields, same order of thought
```

Choices and pitfalls:

| Issue | Advice |
|---|---|
| `getClass() != o.getClass()` vs `instanceof` | `instanceof` respects subclasses (and Liskov) but can break symmetry if a subclass adds fields; `getClass()` is stricter. Best: make the class `final` or use a record |
| Comparing `double`/`float` fields | `Double.compare(a, b) == 0` (handles NaN and ±0); never `==` for hashing `Double` |
| Arrays as fields | `Arrays.equals`/`Arrays.hashCode`, not `.equals` |
| Mutable fields in `equals` | Dangerous (next step) |
| Inheritance with added fields | Can't be done correctly while keeping symmetry and transitivity (*Effective Java* Item 10): prefer composition |
| Using only the id for entities | Reasonable for database entities (identity = primary key), but mind unsaved entities with null ids |

### Records get it right for free

```java
record Account(long id, String owner) {}
new Account(7, "asha").equals(new Account(7, "asha"));         // true
new Account(7, "asha").hashCode() == new Account(7, "asha").hashCode();   // true
```

The compiler generates both from all components, so they can never disagree.

### `Comparable` and `TreeMap`: a different kind of equality

`TreeMap`, `TreeSet` and sorted structures **don't use `hashCode` or `equals`** at all. They use `compareTo` (or a `Comparator`): two keys are "the same" if `compare` returns 0. Make `compareTo` **consistent with equals** (`a.compareTo(b) == 0` ⇔ `a.equals(b)`), or a `TreeSet` and a `HashSet` of the same data will disagree. The classic example is `BigDecimal`: `new BigDecimal("1.0").equals(new BigDecimal("1.00"))` is **false** (different scale) but `compareTo` returns 0, so a `HashSet` keeps both and a `TreeSet` keeps one.

### Debugging equality problems

- `contains` returns false for an element you "know" is there: check `hashCode` is overridden along with `equals`, from the same fields
- Duplicates in a `HashSet`: same cause
- `Set.of(a, b)` throws `IllegalArgumentException: duplicate element`: they are equal
- Test the contract with `EqualsVerifier` (a library that checks all rules including reflexivity, symmetry, hashCode consistency and null handling)

```java
@Test void equalsContract() { EqualsVerifier.forClass(Account.class).verify(); }
```

### Reading the diagram

Three boxes: `key (object)`, `hashCode (bucket)` and `bucket (candidates)`. **The arrow from the key goes through the hash into the bucket; `equals` appears in the next step as the check made inside the bucket box.** Say what happens in the bucket box if `hashCode` is right but `equals` was never overridden.

### What an interviewer will push on

*"Why must you override `hashCode` when you override `equals`?"* "Because hash-based collections find the bucket by hash first. Equal objects must produce equal hashes, otherwise an object equal to a stored key lands in a different bucket and isn't found, even though `equals` would say yes."

*"What if two different keys have the same hash code?"* "That's a collision, and it's allowed. They share a bucket, and `equals` distinguishes them. Only equal objects *must* share a hash code."

> **New words**
> - **`equals`:** defines when two objects are logically the same.
> - **Contract:** the rules `equals` and `hashCode` must obey.
> - **Reflexive / symmetric / transitive:** properties of a well-behaved equality.
> - **Consistent with equals:** `compareTo == 0` exactly when `equals` is true.
> - **`EqualsVerifier`:** a library that tests the contract.
> - **Comparator:** an object defining an ordering.

### Check yourself

**1. What breaks if a class overrides `equals` but not `hashCode`?**
Equal objects have different hash codes, so lookups in hash-based collections may miss existing entries.

**2. Does `TreeMap` use `hashCode`?**
No. It uses `compareTo` or a comparator for ordering and equality.

## 3
### Mutate: lost in the map

The subtle failure. The caption: *"Change a key's field and its bucket is wrong: the entry is still there but cannot be found."* The picture adds `equals (match)` at the end.

### The experiment

```java
class Account {
    long id; String owner;                        // mutable fields, used in equals/hashCode
    Account(long id, String owner) { this.id = id; this.owner = owner; }
    @Override public boolean equals(Object o) { return o instanceof Account a && id == a.id && owner.equals(a.owner); }
    @Override public int hashCode() { return Objects.hash(id, owner); }
}

var key = new Account(7, "asha");
var map = new HashMap<Account, String>();
map.put(key, "VIP");

key.owner = "asha k";                            // mutate the key AFTER inserting it

map.get(key);                                    // null !  the entry is still in the map, but unreachable
map.containsKey(new Account(7, "asha"));         // false too: right content for the old hash, but the stored key no longer equals it
map.size();                                      // 1: it's still there, taking memory, invisible
```

Why: the entry was filed in the bucket for the **old** hash. After mutating, `key.hashCode()` points to a **different** bucket, which has no entry. Searching with the old content finds the old bucket, but `equals` there compares against the mutated key and fails. The entry is **lost**: a memory leak and a correctness bug.

```
put:       hash(7, "asha")    = 31 → bucket 31 holds (key → "VIP")
mutate:    key.owner changed
get(key):  hash(7, "asha k")  = 94 → bucket 94: empty → null
get(old content): bucket 31 → stored key.equals(probe)? owner differs → false
```

The same happens to elements of a `HashSet`, and to objects in a `TreeSet` whose ordering fields change (the tree's invariant breaks, and lookups become unreliable).

### The rule

> **Never mutate an object while it is a key in a hash-based map or an element of a hash-based set** (in a way that changes `equals`/`hashCode`).

Best way to guarantee: **make keys immutable.** That's why `String`, `Integer`, `LocalDate`, `UUID` and records are such good keys.

### Immutable classes: the recipe

From *Effective Java* (Item 17):

1. Make the class **`final`** (or all constructors private) so subclasses can't add mutability
2. Make all fields **`private final`**
3. **No setters**; methods that "change" return a **new** instance
4. **Defensively copy** mutable inputs in the constructor and mutable outputs from accessors
5. Don't let `this` escape during construction

```java
public final class Itinerary {
    private final String traveller;
    private final List<String> stops;                         // mutable type held immutably

    public Itinerary(String traveller, List<String> stops) {
        this.traveller = Objects.requireNonNull(traveller);
        this.stops = List.copyOf(stops);                     // copy in: caller's later changes can't affect us
    }
    public List<String> stops() { return stops; }             // already immutable: safe to return
    public Itinerary withStop(String stop) {                  // "change" = new object
        var s = new ArrayList<>(stops); s.add(stop);
        return new Itinerary(traveller, s);
    }
}
```

A record with defensive copies in its compact constructor does the same in a few lines.

### What immutability buys you

| Benefit | Why |
|---|---|
| **Safe hash keys** | `hashCode` can't change |
| **Thread safety without locks** | Nothing to race on; safe publication with `final` fields |
| **Safe sharing and caching** | No defensive copying on every pass; one instance serves everyone |
| **Simple reasoning** | The value you hold is the value it always was; no "who changed it?" |
| **Failure atomicity** | A failed operation can't leave an object half-modified |
| **Easy testing** | Equal inputs, equal outputs |

Cost: **a new object per change**. For small objects, the JVM's fast allocation and escape analysis make it cheap; for big structures, use **persistent** structures (sharing most of the old version, as in Vavr or Clojure collections) or `StringBuilder`-style builders to assemble, then freeze.

### Immutable versus unmodifiable

```java
List<String> mutable = new ArrayList<>(List.of("a", "b"));
List<String> view = Collections.unmodifiableList(mutable);    // a read-only VIEW
mutable.add("c");                                              // view now shows c!  Not truly immutable

List<String> frozen = List.copyOf(mutable);                    // independent immutable copy
List<String> literal = List.of("a", "b");                      // immutable (nulls rejected, random iteration order for Set/Map.of)
```

Remember: `final` on a **variable** only stops reassignment. `final List<String> xs = new ArrayList<>()` can still be modified.

### Shallow versus deep immutability

An object is **deeply immutable** only if everything it references is immutable too. A class with `final Date created;` isn't immutable (`java.util.Date` is mutable): use `java.time.Instant`/`LocalDate` (immutable) instead. Arrays are always mutable: copy them.

### Where immutability bends

- **Lazy cached fields** (like `String.hash`) are allowed if the effect is idempotent and invisible
- **Entities** with identity and lifecycle (an `Account` whose balance changes) are legitimately mutable: just don't use mutable fields in their `equals`/`hashCode` (use the stable id) and be careful about using them as keys while changing
- **Performance-critical buffers** are mutable by nature: encapsulate them

### Entity equality in JPA, one more trap

Entities often use the database id in `equals`/`hashCode`, but the id is `null` until saved: an entity added to a `HashSet` before `save()` changes hash after it gets an id: the same "mutated key" bug. Options: use a business key (natural, immutable), assign UUIDs at construction, or avoid hash-based collections of unsaved entities.

### A checklist for values you will put in maps

- [ ] `equals` and `hashCode` override together, from the same fields
- [ ] Fields used are `final`; the class is `final` or a record
- [ ] Mutable components are copied in
- [ ] `hashCode` isn't expensive; `equals` handles null and wrong types
- [ ] Verified with `EqualsVerifier` or a quick test (`put`, `get` with an equal copy)

### The whole answer, in one minute

> "A hash map finds a key in two steps: `hashCode` picks a bucket, which narrows the search to a few entries, and `equals` picks the exact one. That's why equal objects must have equal hash codes, so override both together from the same fields, or let a record generate them; a constant hash is legal but turns the map into a list. And the hash is computed at insertion, so mutating a key's fields afterwards leaves the entry in the old bucket, still counted but unfindable. So keys must be immutable: final class, private final fields, no setters, defensive copies of mutable inputs, and 'changes' that return new objects. Immutable values are also safe to share across threads and cache, at the cost of allocating a new object per change."

### Reading the diagram

Four boxes: `key (object)` → `hashCode (bucket)` → `bucket (candidates)` → `equals (match)`. **Mutating the key changes the first arrow's result while the entry stays in the third box: the chain no longer connects.** Say which box holds the stale information after `key.owner = "asha k"`.

### What an interviewer will push on

*"What happens if you mutate an object after using it as a HashMap key?"* "Its hash code changes, but the entry stays in the bucket chosen from the old hash, so lookups search the wrong bucket and `get` returns null even though `size` still counts the entry. Keys should be immutable."

*"How do you make a class immutable?"* "Make it final, fields private and final, no setters, copy mutable inputs and outputs defensively, and return new instances for changes. In modern Java, records with defensive copies in the compact constructor are the shortest way."

> **New words**
> - **Immutable:** can't change after construction.
> - **Unmodifiable view:** a read-only wrapper over something that may still change.
> - **Defensive copy:** copying mutable data across a boundary.
> - **Persistent data structure:** an immutable structure sharing parts between versions.
> - **Safe publication:** making an object visible to other threads correctly.
> - **Natural / business key:** an identifier from the domain, such as an email.
> - **Entity:** an object with identity and a lifecycle.

### Check yourself

**1. After mutating a key's field, why does `map.get(key)` return null?**
The new hash points to a different bucket than the one where the entry was stored.

**2. Is `final List<String> xs = new ArrayList<>()` immutable?**
No. `final` stops reassigning the variable; the list can still be modified.
