## 1
### List: ordered and indexed

Think of a **row of numbered lockers in a gym**. Locker 0 is first, locker 1 next, and so on. If you know the number you walk straight to it, no matter how long the row. If you need to put a new locker at the *front*, though, every other locker must shuffle one place along, and if you need to find a locker holding a particular towel, you must open them one by one. A Python **list** is that row: an ordered sequence you reach by position.

The caption: *"Append and index are fast; inserting at the front and searching are not."* The picture shows one box: `list (ordered)`.

### Creating and using lists

```python
orders = ["chai", "samosa", "jalebi"]

print(orders[0])        # chai        first item (indexes start at 0)
print(orders[-1])       # jalebi      negative counts from the end
print(orders[1:3])      # ['samosa', 'jalebi']   a slice: start included, stop excluded
print(orders[::-1])     # reversed copy
print(len(orders))      # 3
```

**Slices** return a *new* list (a shallow copy of that part, from the first lesson), and they never raise an error for out-of-range bounds, while a single index does (`IndexError`).

```python
orders.append("lassi")              # add at the end
orders.extend(["tea", "coffee"])    # add several
orders.insert(0, "water")           # add at a position (slow at the front, see below)
orders.remove("samosa")             # remove the first equal item (ValueError if absent)
last = orders.pop()                 # remove and return the last item
first = orders.pop(0)               # remove and return item 0
orders.sort()                       # sort in place
orders.sort(key=len)                # by length
sorted_copy = sorted(orders)        # returns a new list; original unchanged
```

Lists are **mutable**: `append`, `sort`, `remove` change the list itself and return `None`, a frequent mistake is `orders = orders.sort()`, which sets `orders` to `None`.

### How a list is stored, and why that sets the speed

A list is a **dynamic array**: a contiguous block of memory holding *references* (arrows) to the items.

```
index:    0     1     2     3
        ┌────┬────┬────┬────┬ ─ ─ ─ spare room ─ ─ ┐
        │ •  │ •  │ •  │ •  │                       │
        └─┼──┴─┼──┴─┼──┴─┼──┴───────────────────────┘
          ▼    ▼    ▼    ▼
        "chai" ...  (the objects live elsewhere)
```

Because each slot is the same size, Python computes the address of item *i* directly: `start + i × slot_size`. That makes **indexing O(1)** (constant time, however long the list). When the array fills up, Python allocates a bigger block (about 12% larger in CPython, giving "over-allocation"), copies the references across, and carries on; this happens rarely, so `append` is **amortised O(1)**.

| Operation | Cost | Why |
|---|---|---|
| `lst[i]`, `lst[i] = x` | O(1) | Address arithmetic |
| `lst.append(x)` | O(1) amortised | Writes into spare room; occasional resize |
| `lst.pop()` | O(1) | Removes the last slot |
| `lst.insert(0, x)`, `lst.pop(0)` | **O(n)** | Every later reference shifts one place |
| `x in lst`, `lst.index(x)`, `lst.remove(x)` | **O(n)** | Scans item by item |
| `lst.sort()` | O(n log n) | Timsort, very fast on partly sorted data |
| `len(lst)` | O(1) | The size is stored |
| `lst + other` | O(n + m) | Builds a new list |

Concretely: with a million items, `lst.append(x)` takes microseconds, but `lst.pop(0)` moves 999,999 references each time. A queue built on `pop(0)` in a loop is quadratically slow: use `collections.deque` (step 4).

### Searching: `in` on a list is a scan

```python
if "jalebi" in orders:      # checks each element until found: O(n)
    ...
```

Fine for ten items; ruinous inside a loop over a hundred thousand. For repeated membership tests, convert to a **set** (step 3) or keep the data sorted and use `bisect`:

```python
import bisect
prices = [5, 15, 20, 30, 50]            # must stay sorted
pos = bisect.bisect_left(prices, 20)    # 2, found by binary search in O(log n)
bisect.insort(prices, 25)               # insert and keep sorted
```

### Common patterns

```python
# Remove duplicates, preserving order
unique = list(dict.fromkeys(["chai", "tea", "chai"]))        # ['chai', 'tea']

# Flatten one level
tables = [["chai"], ["tea", "coffee"]]
flat = [item for row in tables for item in row]               # ['chai', 'tea', 'coffee']

# Unpacking
first, *middle, last = [1, 2, 3, 4, 5]                        # 1, [2, 3, 4], 5

# Swapping
a, b = b, a
```

### Lists versus tuples

A **tuple** is an immutable sequence: `point = (3, 4)`. Use a tuple for a fixed-size record of related values (coordinates, a row of heterogeneous fields, a dictionary key); use a list for a collection of similar items that may grow or change. Tuples are slightly smaller and faster and, being immutable, hashable when their contents are.

### Lists versus arrays

A list of a million integers stores a million references to separate int objects (about 8 bytes per reference plus about 28 bytes per int object). For numeric work with large data, NumPy arrays (the data module) store raw numbers contiguously and compute 10–100× faster. The standard `array` module and `bytes`/`bytearray` suit compact simple data.

### Reading the diagram

One box: `list (ordered)`. **The first container in the picture is the one you reach for by default: it keeps the items in the order you put them and lets you jump to any position directly.** Say which list operations are fast and which are slow, and which structure replaces the list when you pop from the front often.

### What an interviewer will push on

*"What is the time complexity of common list operations?"* "Indexing and append are O(1), the latter amortised thanks to over-allocation; inserting or popping at the front, `in`, `index` and `remove` are O(n); sort is O(n log n). So repeated membership tests belong on a set, and queue-style access on a deque."

*"Why is `lst = lst.sort()` a bug?"* "`sort` sorts in place and returns `None`, so it overwrites the list with `None`; use `lst.sort()` or `sorted(lst)`."

> **New words**
> - **List:** an ordered, mutable sequence.
> - **Index / slice:** a position / a sub-range of a sequence.
> - **Dynamic array:** a resizable contiguous block of references.
> - **Amortised O(1):** cheap on average despite occasional resizes.
> - **Timsort:** Python's adaptive sorting algorithm.
> - **Tuple:** an immutable sequence.
> - **`bisect`:** binary search helpers for sorted lists.
> - **Over-allocation:** spare capacity left for future appends.

### Check yourself

**1. Why is `lst.pop(0)` slow for long lists?**
Every remaining reference shifts one position left, so it costs O(n).

**2. What does `[1, 2, 3][5:10]` return?**
An empty list: slices tolerate out-of-range bounds.

## 2
### Dict: lookup by key

The caption: *"The workhorse for counting, grouping and caching."* The picture adds `dict (key to value)`: `list → dict`.

### The telephone directory

A list is like a notebook where you find a person by flipping through. A **dictionary** is like a phone directory *indexed by name*: give the name, get the number at once, without reading every entry. In Python:

```python
menu = {"chai": 15, "samosa": 20, "jalebi": 30}

print(menu["samosa"])             # 20
menu["lassi"] = 40                # add or update
del menu["jalebi"]                # remove
print("chai" in menu)             # True   (tests keys, fast)
print(menu.get("pizza"))          # None   (no error for a missing key)
print(menu.get("pizza", 0))       # 0      (a default)
```

A missing key with `[]` raises `KeyError`; `.get` returns a default. Since Python 3.7 dictionaries keep **insertion order**.

### Why lookup is fast: hashing

A dictionary is a **hash table**. To store a key, Python computes its **hash**, an integer derived from the key's value, and uses it to choose a slot in an internal array. To look it up, it computes the same hash and goes straight to that slot. No scanning:

```
hash("samosa") → 8123049...  →  slot  8123049 mod table_size  →  entry ("samosa", 20)
```

| Operation | Average | Worst |
|---|---|---|
| `d[k]`, `d[k] = v`, `k in d`, `del d[k]` | **O(1)** | O(n) (many keys colliding, very rare in practice) |
| Iterate all items | O(n) | |
| `len(d)` | O(1) | |

If two keys land in the same slot (a **collision**), Python probes for another free slot nearby. The table is resized when it becomes about two-thirds full, to keep collisions rare.

This is why keys must be **hashable** (an immutable value with a stable hash, from the first lesson): `str`, `int`, `float`, `tuple` of hashables, `frozenset`, and objects that define `__hash__`. Lists and dicts can't be keys. Equal keys must have equal hashes: `1`, `1.0` and `True` are the same key.

```python
d = {}
d[1] = "int"; d[1.0] = "float"; d[True] = "bool"
print(d)                           # {1: 'bool'}   all three are the same key!
```

### Iterating

```python
for name in menu: ...                       # keys
for price in menu.values(): ...
for name, price in menu.items(): ...        # the usual loop
```

Do not add or remove keys while iterating (`RuntimeError: dictionary changed size during iteration`); loop over `list(menu)` or build a new dict.

### The three jobs: counting, grouping, caching

**Counting** how often each item appears:

```python
words = "chai samosa chai tea chai samosa".split()
counts = {}
for w in words:
    counts[w] = counts.get(w, 0) + 1
print(counts)           # {'chai': 3, 'samosa': 2, 'tea': 1}
```

**Grouping** items by a property:

```python
orders = [("table1", "chai"), ("table2", "tea"), ("table1", "samosa")]
by_table = {}
for table, item in orders:
    by_table.setdefault(table, []).append(item)
print(by_table)         # {'table1': ['chai', 'samosa'], 'table2': ['tea']}
```

`setdefault(key, default)` returns the existing value or inserts the default first, avoiding an `if key not in d` check. (Step 4 shows `defaultdict` and `Counter`, which do these even more directly.)

**Caching** results you've computed:

```python
cache = {}
def square(n):
    if n not in cache:
        cache[n] = n * n       # compute once
    return cache[n]
```

(`functools.cache` automates this.) A dict is also the natural way to **index records by id**: `students = {s.id: s for s in student_list}` turns repeated O(n) searches into O(1) lookups. This single trick fixes many slow programs.

### Updating and merging

```python
defaults = {"sugar": 1, "size": "regular"}
custom = {"sugar": 0}
merged = defaults | custom                  # Python 3.9+: {'sugar': 0, 'size': 'regular'}   later wins
defaults.update(custom)                     # in place
combined = {**defaults, **custom, "table": 7}     # unpacking into a new dict
```

### Dictionary comprehension, invert, sort

```python
prices_with_gst = {name: round(p * 1.05, 2) for name, p in menu.items()}
inverse = {v: k for k, v in menu.items()}                          # only safe if values are unique and hashable
by_price = dict(sorted(menu.items(), key=lambda kv: kv[1]))        # dicts keep order, so sort then rebuild
cheapest = min(menu, key=menu.get)                                  # key with the smallest value
```

### Nested data and JSON

Dictionaries mirror JSON objects, so they are the standard in-memory form for API data:

```python
order = {"id": 812, "customer": {"name": "Asha", "phone": "98xxxxxx01"}, "items": [{"sku": "TEA", "qty": 2}]}
print(order["customer"]["name"])                   # Asha
qty = order.get("coupon", {}).get("discount", 0)   # tolerant chained lookup
```

For records with a fixed shape, prefer a **dataclass** or `TypedDict` (the classes lesson) so typos are caught.

### Dict pitfalls

| Pitfall | Fix |
|---|---|
| `KeyError` on missing keys | `.get`, `in` check, `defaultdict` |
| Mutable values shared by `dict.fromkeys(keys, [])` (all keys share one list) | `{k: [] for k in keys}` |
| Using floats as keys (`0.1 + 0.2`) | Use ints/strings/Decimals |
| Modifying during iteration | Iterate over a copy |
| Unhashable keys | Convert (`tuple(lst)`, `frozenset(s)`) |
| Assuming an order in older code | Insertion order is guaranteed from 3.7 |

### Reading the diagram

Two boxes: `list (ordered)` and `dict (key to value)`. **Moving from the list to the dict is moving from "where is it in the row" to "what is it called": the key replaces the position as the way to find something.** Say how a dict turns a repeated search through 10,000 students by id into a fast lookup.

### What an interviewer will push on

*"How does a dictionary achieve O(1) lookup?"* "It's a hash table: the key's hash picks a slot in an array, so lookup goes directly there, probing past collisions, and the table resizes to stay sparse. Keys must be hashable because their hash must not change."

*"How would you count word frequencies?"* "A `Counter` from `collections`, or a dict with `counts[w] = counts.get(w, 0) + 1`; both O(n) over the words; `Counter.most_common(k)` gives the top k."

> **New words**
> - **Dictionary (dict):** a mapping from unique keys to values.
> - **Hash table:** a structure that finds entries via key hashes.
> - **Hash:** an integer computed from a value.
> - **Collision:** two keys mapping to the same slot.
> - **Hashable:** immutable with a stable hash.
> - **`.get` / `setdefault`:** safe lookup / insert-if-missing.
> - **Insertion order:** dicts remember the order keys were added.
> - **Dict comprehension:** builds a dict in one expression.

### Check yourself

**1. Why can't a list be a dictionary key?**
It's mutable, so its hash could change and the entry would be lost.

**2. What does `d = {1: "a", True: "b"}` contain?**
One entry, `{1: 'b'}`, since `1` and `True` are equal and hash the same.

## 3
### Set: membership and algebra

The caption: *"Union, intersection and difference express intent directly."* The picture adds `set (unique)`: `list → dict → set`.

### A guest list with no duplicates

A **set** is an unordered collection of **unique, hashable** items, like a guest list where nobody appears twice and order doesn't matter. Under the hood it's a dictionary with keys only, so it shares the dictionary's speed:

```python
tea_drinkers = {"Asha", "Ravi", "Meena"}
coffee_drinkers = {"Ravi", "Kiran"}

print("Asha" in tea_drinkers)      # True     O(1) membership
tea_drinkers.add("Dev")
tea_drinkers.discard("Meena")      # no error if absent (remove() raises KeyError)
print(len(tea_drinkers))
```

`{}` makes an empty **dict**, not a set: use `set()`. To make a set from other data: `set(["a", "b", "a"])` gives `{'a', 'b'}`.

### Why use a set

**1. Fast membership:** `x in some_set` is O(1) versus O(n) for a list. The difference:

```python
import time
big_list = list(range(1_000_000))
big_set = set(big_list)
# Searching 1,000 random values:
#   list: each `in` may scan up to 1,000,000 items → seconds in total
#   set : each `in` is one hash lookup → milliseconds
```

**2. Removing duplicates:** `unique = set(items)` (order is lost; use `dict.fromkeys(items)` to keep first-seen order).

**3. Expressing relationships between groups**, directly:

| Operation | Operator | Method | Meaning (tea vs coffee) |
|---|---|---|---|
| Union | `a \| b` | `a.union(b)` | Anyone who drinks either |
| Intersection | `a & b` | `a.intersection(b)` | Drinks **both** |
| Difference | `a - b` | `a.difference(b)` | Tea only |
| Symmetric difference | `a ^ b` | `a.symmetric_difference(b)` | Exactly one of the two |
| Subset | `a <= b` | `a.issubset(b)` | Every tea drinker is in b |
| Disjoint | | `a.isdisjoint(b)` | No overlap |

```python
print(tea_drinkers | coffee_drinkers)    # everyone
print(tea_drinkers & coffee_drinkers)    # {'Ravi'}
print(tea_drinkers - coffee_drinkers)    # tea only
```

```
 tea:    Asha  Dev  [Ravi]
 coffee:             [Ravi]  Kiran
                      └ intersection
```

Compare the loop-based way to find who is in both lists:

```python
both = [name for name in tea_list if name in coffee_list]     # O(n × m) with lists
both = set(tea_list) & set(coffee_list)                       # O(n + m) and says what it means
```

### Practical uses

| Task | Set solution |
|---|---|
| Which required fields are missing? | `required - set(data)` |
| Has any item repeated? | `len(items) != len(set(items))` |
| Users who bought A but not B | `bought_a - bought_b` |
| Visited nodes in graph search | `visited = set()`; `if node in visited:` |
| Permission checks | `{"read", "write"} <= user_permissions` |
| Tags shared by two articles | `tags1 & tags2` |

```python
required = {"name", "phone", "email"}
submitted = {"name": "Asha", "email": "a@x.com"}
missing = required - submitted.keys()          # {'phone'}   (dict key views behave like sets)
```

### Set rules and traps

- **No order**, no indexing: `s[0]` fails; iteration order isn't something to rely on (strings' hashes are randomised between runs)
- Elements must be **hashable**: no lists or dicts inside. Use tuples, or `frozenset` for a set-of-sets
- `frozenset` is the **immutable** set (hashable, so it can be a dict key or another set's element)
- Set comprehension: `{len(w) for w in words}`
- Sets use memory (roughly 3–4× a list of the same size) because the table stays sparse

### Choosing among list, dict, set, tuple

| You need | Choose |
|---|---|
| Ordered items, duplicates allowed, index access | **list** |
| Fixed-size record, or a key made of several values | **tuple** |
| Look up a value by a key; count; group; cache | **dict** |
| Uniqueness, fast `in`, set algebra | **set** |
| Queue/stack with fast ends | `deque` (next step) |
| Large numeric arrays | NumPy |

```python
# A common upgrade: replace a repeated list search with a set
valid_ids = {1, 2, 3, 5, 8}               # built once
accepted = [r for r in requests if r.id in valid_ids]
```

### Reading the diagram

Three boxes: `list (ordered)`, `dict (key to value)` and `set (unique)`. **Each step drops something: the dict drops "position" in favour of a key, and the set drops the values too, keeping only "is it in the group or not", which is why membership and group algebra are so quick.** Say which operator gives people who drink tea but not coffee.

### What an interviewer will push on

*"When would you use a set instead of a list?"* "When I need uniqueness or fast membership tests, or set operations such as union, intersection and difference; membership in a set is O(1) on average whereas a list scan is O(n), at the cost of ordering and extra memory."

*"How do you remove duplicates while keeping order?"* "`list(dict.fromkeys(items))`, because dicts preserve insertion order and keys are unique; `set(items)` would lose the order."

> **New words**
> - **Set:** an unordered collection of unique hashable items.
> - **Union / intersection / difference:** combine / overlap / subtract sets.
> - **`frozenset`:** an immutable, hashable set.
> - **Membership test:** checking `x in collection`.
> - **Set comprehension:** builds a set in one expression.
> - **Disjoint:** having no common elements.
> - **Subset:** every element is in the other set.
> - **Symmetric difference:** items in exactly one set.

### Check yourself

**1. How do you create an empty set?**
`set()`, since `{}` is an empty dict.

**2. What does `{1, 2, 3} - {2}` give?**
`{1, 3}`.

## 4
### Toolbox: collections

The caption: *"`Counter`, `defaultdict`, `deque` and `namedtuple` remove most hand-written bookkeeping."* The picture adds `deque (both ends)`: `list → dict → set → deque`.

The standard library module `collections` adds specialised containers. Each replaces a chunk of fiddly code with a name that says what you mean.

### `Counter`: counting made trivial

```python
from collections import Counter

words = "chai samosa chai tea chai samosa".split()
counts = Counter(words)
print(counts)                    # Counter({'chai': 3, 'samosa': 2, 'tea': 1})
print(counts["chai"])            # 3
print(counts["pizza"])           # 0   (missing keys count as zero, no KeyError)
print(counts.most_common(2))     # [('chai', 3), ('samosa', 2)]
counts.update(["tea", "tea"])    # add more
print(counts["tea"])             # 3
```

`Counter` is a dict subclass, so `counts.items()`, `len(counts)` and so on work. It also supports arithmetic: `c1 + c2`, `c1 - c2` (dropping non-positive), `c1 & c2` (minimum), `c1 | c2` (maximum). Typical uses: word frequencies, top-k problems, anagram checks (`Counter(a) == Counter(b)`), inventory tallies.

### `defaultdict`: no more "if key not in d"

```python
from collections import defaultdict

by_table = defaultdict(list)           # missing key → create an empty list automatically
for table, item in [("t1", "chai"), ("t2", "tea"), ("t1", "samosa")]:
    by_table[table].append(item)
print(dict(by_table))                  # {'t1': ['chai', 'samosa'], 't2': ['tea']}

totals = defaultdict(int)              # missing → 0
for item, price in [("chai", 15), ("tea", 10), ("chai", 15)]:
    totals[item] += price
```

The argument is a **factory** called with no arguments to create the default: `list`, `int`, `set`, `lambda: [0, 0]`. Careful: *reading* a missing key inserts it (`d["x"]` creates an entry), so `if d["x"]` changes the dict; use `in` or `.get` when you don't want that.

### `deque`: a queue that is fast at both ends

A list is slow at the front (step 1). A **deque** ("deck", double-ended queue) is a linked set of blocks that adds and removes at **either end in O(1)**:

```python
from collections import deque

queue = deque(["Asha", "Ravi"])
queue.append("Meena")              # join the back
queue.appendleft("VIP")            # join the front
print(queue.popleft())             # VIP   O(1), unlike list.pop(0)
print(queue.pop())                 # Meena
queue.rotate(1)                    # rotate right by one
```

Uses: **queues** (breadth-first search, task queues), **sliding windows**, and a bounded history with `deque(maxlen=5)`, which automatically discards the oldest item when a sixth arrives:

```python
last_orders = deque(maxlen=3)
for o in ["a", "b", "c", "d", "e"]:
    last_orders.append(o)
print(last_orders)                  # deque(['c', 'd', 'e'], maxlen=3)
```

Trade-off: a deque is slow for indexing in the *middle* (O(n)); use a list when you need random access, a deque when you work at the ends. For thread-safe producer/consumer queues use `queue.Queue`.

### `namedtuple`: tuples with field names

```python
from collections import namedtuple

Point = namedtuple("Point", ["x", "y"])
p = Point(3, 4)
print(p.x, p[1])                    # 3 4    access by name or position
x, y = p                            # still unpacks like a tuple
print(p._replace(x=10))             # Point(x=10, y=4)   returns a new one (immutable)
```

It's a lightweight, immutable record. Today a **dataclass** (the classes lesson) or `typing.NamedTuple` (with type hints) is usually nicer:

```python
from typing import NamedTuple
class Order(NamedTuple):
    table: int
    item: str
    qty: int = 1
```

### `ChainMap` and `OrderedDict`

- **`ChainMap(overrides, defaults)`** looks up through several dicts in order, great for layered settings (command-line over config file over defaults) without merging copies
- **`OrderedDict`** is rarely needed now (plain dicts preserve order), except for `move_to_end` and order-sensitive equality; used for simple LRU caches

```python
from collections import ChainMap
settings = ChainMap({"sugar": 0}, {"sugar": 1, "size": "regular"})
print(settings["sugar"], settings["size"])      # 0 regular
```

### Related standard-library helpers

| Tool | Use |
|---|---|
| `heapq` | A **priority queue** on a list: `heappush`, `heappop`, `nlargest(k, items)` |
| `bisect` | Binary search in a sorted list |
| `itertools` | `groupby`, `chain`, `islice`, `combinations`, `product`, `accumulate`, lazy and memory-light |
| `functools.lru_cache` / `cache` | Memoise a function |
| `array` | Compact typed numeric arrays |
| `queue.Queue` | Thread-safe queues |
| `dataclasses` | Records with generated methods |

```python
import heapq
orders = [(2, "tea"), (1, "chai"), (3, "juice")]       # (priority, item)
heapq.heapify(orders)
print(heapq.heappop(orders))                            # (1, 'chai')   smallest first
print(heapq.nlargest(2, [5, 1, 9, 3]))                  # [9, 5]
```

### A worked example: busiest tables

Given order lines, report the three tables with the most items, and the last five orders seen:

```python
from collections import Counter, deque

lines = [("t1", "chai"), ("t2", "tea"), ("t1", "samosa"), ("t3", "chai"),
         ("t1", "jalebi"), ("t2", "chai"), ("t4", "tea")]

per_table = Counter(table for table, _ in lines)
print(per_table.most_common(3))          # [('t1', 3), ('t2', 2), ('t3', 1)]

recent = deque(lines, maxlen=5)          # keeps only the last five
print(list(recent)[0])                   # ('t1', 'samosa')   the oldest of the last five
```

Trace: tallies are t1: 3, t2: 2, t3: 1, t4: 1; `most_common(3)` picks the top three (ties keep first-seen order); the seven lines pushed through a window of five leave lines 3–7, so the oldest kept is the third line, `('t1', 'samosa')`.

### The whole answer, in one minute

> "A list is an ordered dynamic array: indexing and append are O(1), but inserting or popping at the front, searching with `in`, and `remove` are O(n). A dict is a hash table giving O(1) average lookup by hashable key and is the tool for counting, grouping, caching and indexing records by id. A set is a dict of keys only, with O(1) membership, uniqueness and union, intersection and difference that state intent directly, and a tuple is an immutable fixed record that can be a key. Then `collections` removes boilerplate: `Counter` for tallies and `most_common`, `defaultdict` for grouping without key checks, `deque` for O(1) work at both ends and bounded windows, and `namedtuple` or a dataclass for named records, with `heapq` for priority queues and `bisect` for sorted lists. I choose by the access pattern: position, key, membership or ends."

### Reading the diagram

Four boxes: `list (ordered)`, `dict (key to value)`, `set (unique)` and `deque (both ends)`. **Each box is the right answer to a different question: where, which name, is it in, and what is at the front; picking the container by the question you ask most often is most of the skill.** Say which container you'd use for a first-come-first-served line where people join at the back and leave from the front.

### What an interviewer will push on

*"Which structure for a FIFO queue?"* "`collections.deque`: `append` and `popleft` are both O(1), whereas `list.pop(0)` is O(n); for thread-safe producer-consumer I'd use `queue.Queue`."

*"Counter versus defaultdict(int)?"* "Both count; `Counter` also gives `most_common`, arithmetic between counters, `update` with iterables and returns zero for missing keys without inserting them, while `defaultdict` is more general for grouping into lists or sets."

> **New words**
> - **`Counter`:** a dict subclass for counting hashable items.
> - **`defaultdict`:** a dict that creates missing values with a factory.
> - **`deque`:** a double-ended queue with O(1) ends.
> - **`namedtuple`:** a tuple whose fields have names.
> - **`ChainMap`:** layered lookup through several dicts.
> - **`heapq`:** priority-queue functions on a list.
> - **Sliding window:** a moving view over the last n items.
> - **Factory:** a callable that creates a default value.

### Check yourself

**1. What does `deque(maxlen=3)` do when a fourth item is appended?**
It discards the oldest item from the other end so only three remain.

**2. What happens when you read a missing key from a `defaultdict(list)`?**
It creates the key with an empty list and returns it, so reading changes the dict.
