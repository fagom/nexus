## 1
### What callers see

Think of the notebook a chai-stall owner in Mumbai keeps beside the stove. Regulars ask, "the usual?", and instead of working out each person's order from scratch, the owner glances at the notebook: *Mr. Iyer, less sugar, ginger*. Looking it up is faster than remembering or asking again. But the notebook has limited pages, so when it fills up, something must be crossed out to make room. And some notes go stale: Mr. Iyer stopped taking ginger last month.

A **cache** is that notebook: a small, fast place that remembers the results of slow work (a database query, a network call, an expensive calculation) so that asking again is cheap. Designing one as a **library** other programmers will use is a classic low-level design prompt, because the *interface* looks tiny and the *engineering* underneath is not: eviction, expiry, concurrency, and what happens when many callers ask for the same missing thing at once.

The caption fixes the starting point: *"get, put, invalidate, and get_or_load. State the capacity unit: entries or bytes."*

### The public API

```python
class Cache(Generic[K, V]):
    def get(self, key: K) -> V | None: ...
    def put(self, key: K, value: V, ttl: float | None = None) -> None: ...
    def invalidate(self, key: K) -> None: ...
    def get_or_load(self, key: K, loader: Callable[[K], V]) -> V: ...
    def stats(self) -> CacheStats: ...        # step 7
```

- **`get(key)`:** return the value if present and not expired, else `None` (a *miss*)
- **`put(key, value, ttl=None)`:** store, optionally with a **time to live** (how long it stays valid)
- **`invalidate(key)`:** remove it now, because we know it's stale (after a database update)
- **`get_or_load(key, loader)`:** the most useful call: *return the cached value, or run `loader(key)`, store the result and return it.* It is the call callers actually want, and where the hardest bug (the stampede, step 5) lives

### Requirements, written down

```
In-process, in-memory cache usable from many threads.
Bounded: when full, evict something by a configurable policy (LRU, LFU, FIFO).
Optional expiry per entry (TTL).
get_or_load that does not hit the source more than once for the same key at once.
Observable: hits, misses, evictions, load time, errors.
Out of scope: persistence to disk, distribution across machines.
```

### The first decision: what is "capacity"?

*"State the capacity unit: entries or bytes."* This sounds like trivia and decides the design:

| Capacity unit | Meaning | Good for | Catch |
|---|---|---|---|
| **Entries** | At most 10,000 items | Uniformly-sized values (user records) | A few huge values can exhaust memory |
| **Bytes (weight)** | At most 200 MB total | Mixed sizes (images, JSON blobs) | You must measure each value's size, and eviction may need to remove several small entries to fit one large one |

An entry-count cache is simplest. A weight-based cache takes a `weigher(key, value) -> int` function and tracks a running total. Say which you choose and why: *"I'll count entries first, with a `weigher` hook if we need bytes."*

### Who are the callers?

A typical use: a web service that looks up product details.

```python
product = cache.get_or_load(product_id, lambda pid: db.fetch_product(pid))
```

Every request gets the product; only the first (and those after eviction or expiry) pay the database cost. If the cache is well tuned, 95% of requests never touch the database.

### Why a cache library is hard

Four pressures meet:

1. **Speed:** `get` should be O(1), no scanning
2. **Bounded memory:** it must forget things
3. **Freshness:** stale answers can be wrong, so entries expire or are invalidated
4. **Concurrency:** many threads, with no corrupted state and no thundering herd

Each of the next steps solves one.

### Reading the diagram

Two boxes: `caller` and `Cache`, joined by `c>api`. **Callers only see the API.** Everything else in the lesson is hidden behind these four calls. Before moving on, say which API call you'd use after updating a product's price in the database.

### What an interviewer will push on

*"Design a cache library."* "I'd start with the API: get, put with an optional TTL, invalidate, and get_or_load, and state the capacity unit, entries to start, with a weigher if memory by bytes matters. Then eviction behind an interface, expiry, protection against many callers loading the same key, thread safety, and metrics."

*"Why is `get_or_load` important?"* "It's the call callers actually want, and it's where a naive design fails: if a popular key is missing, many threads all hit the slow source at once. Handling that is a core feature, not an afterthought."

> **New words**
> - **Cache:** a fast store of results to avoid repeating slow work.
> - **Hit / miss:** finding the key in the cache, or not.
> - **TTL (time to live):** how long an entry stays valid.
> - **Invalidate:** remove an entry because it's known to be stale.
> - **Weigher:** a function that reports an entry's size.
> - **Loader:** the function that produces a value on a miss.

### Check yourself

**1. What is the difference between entries and bytes as capacity?**
Entries counts items regardless of size; bytes (weight) counts total memory used and handles mixed sizes.

**2. Which call should run after the underlying data changes?**
`invalidate(key)`, so the next read reloads fresh data.

## 2
### Storage: a map plus an order

How do we make `get` fast *and* know what to throw away? The caption: *"The map finds entries; a separate structure remembers which to drop. Both are updated together."*

### Why one structure isn't enough

- A **hash map** (Python `dict`) gives O(1) lookup by key, but remembers nothing useful about *recency* (which entry was used least recently)
- A **list ordered by recency** knows which to drop, but finding a key in it is O(n)

So we combine two structures that each do what the other can't, and **keep them in step**: every operation updates both.

### The classic: hash map + doubly linked list (for LRU)

**LRU** (least recently used) drops the entry that hasn't been touched for the longest time. The idea: *what you used recently, you'll likely use again.*

```
map:   key → node
list:  head ⇄ [most recent] ⇄ ... ⇄ [least recent] ⇄ tail
```

- **`get(k)`:** look up the node in the map, **move it to the front** of the list (now most recent), return its value. O(1), since a doubly linked list can unlink and relink a node in constant time given the node
- **`put(k, v)`:** if present, update and move to the front; if new, add to the front and, if over capacity, **remove the node at the back** and delete its key from the map. O(1)

### A minimal implementation

```python
class _Node:
    __slots__ = ("key", "value", "prev", "next")
    def __init__(self, key=None, value=None):
        self.key, self.value, self.prev, self.next = key, value, None, None

class LruStore:
    def __init__(self, capacity: int):
        self._cap = capacity
        self._map: dict = {}
        self._head, self._tail = _Node(), _Node()           # sentinels
        self._head.next, self._tail.prev = self._tail, self._head

    def _unlink(self, n):
        n.prev.next, n.next.prev = n.next, n.prev

    def _push_front(self, n):
        n.next, n.prev = self._head.next, self._head
        self._head.next.prev = n
        self._head.next = n

    def get(self, key):
        n = self._map.get(key)
        if n is None:
            return None
        self._unlink(n); self._push_front(n)                # mark most recent
        return n.value

    def put(self, key, value):
        n = self._map.get(key)
        if n:
            n.value = value
            self._unlink(n); self._push_front(n)
            return
        n = _Node(key, value)
        self._map[key] = n
        self._push_front(n)
        if len(self._map) > self._cap:
            lru = self._tail.prev                            # the oldest
            self._unlink(lru)
            del self._map[lru.key]                           # forget it in BOTH structures
```

**Sentinel nodes** (`head` and `tail` that hold no data) remove all the "is this the first/last node?" special cases, a common trick.

### Trace: capacity 3

```
put A, put B, put C     list: C B A        (front = most recent)
get A                   list: A C B        (A moved to the front)
put D                   over capacity: remove the back = B   → list: D A C
get B → miss            B was evicted
```

The oldest unused (B) went, not A, which was just used. That is the behaviour LRU promises.

### "Both are updated together"

Every code path that touches one structure touches the other. Forget to `del self._map[lru.key]` and the map points to a node that's no longer in the list: a **dangling entry** that leaks memory and returns stale values. The same coupling returns when we add expiry (step 4) and eviction policies (step 3): **a key must be removed from every structure that mentions it.** Put this removal in **one private method** (`_remove(key)`) and always call it.

### Python shortcut

Python has `collections.OrderedDict`, a dict that remembers insertion order and can move a key to the end in O(1):

```python
from collections import OrderedDict

class LruStore:
    def __init__(self, cap): self._cap, self._d = cap, OrderedDict()
    def get(self, k):
        if k not in self._d: return None
        self._d.move_to_end(k)                   # mark most recent
        return self._d[k]
    def put(self, k, v):
        self._d[k] = v
        self._d.move_to_end(k)
        if len(self._d) > self._cap:
            self._d.popitem(last=False)          # drop the oldest
```

In an interview, **write the linked-list version** (it shows you understand why it's O(1)) and mention that `OrderedDict` is the practical choice.

### Costs

| Operation | Time | Space |
|---|---|---|
| `get` | O(1) | : |
| `put` (with eviction) | O(1) | O(capacity) |
| Memory per entry | map entry + node (two pointers) + key + value | |

The overhead per entry (two pointers, a map slot) matters for caches of tiny values. If values are 8 bytes, the bookkeeping may be larger than the data.

### Reading the diagram

A third box, `entries`, joins the cache (`api>map`). **The API calls go to one structure that is really two kept in step.** Say what would break if `put` evicted a node from the list but forgot to delete its key from the map.

### What an interviewer will push on

*"How do you implement an LRU cache with O(1) operations?"* "A hash map from key to node plus a doubly linked list ordered by recency. A get moves the node to the front; a put adds at the front and evicts from the back when over capacity, removing the key from the map as well. Sentinel nodes avoid edge cases. In Python I'd use an OrderedDict."

*"Why is a plain dict not enough?"* "It finds keys quickly but has no cheap way to know which one was used least recently. The list supplies that order, and both must be updated together."

> **New words**
> - **LRU (least recently used):** evict the entry unused for the longest time.
> - **Doubly linked list:** a list where each node points to the previous and next, allowing O(1) removal.
> - **Sentinel node:** a dummy node that removes boundary special cases.
> - **Dangling entry:** a reference to something that no longer exists.
> - **`OrderedDict`:** a dictionary that keeps and can reorder key order.

### Check yourself

**1. Why does a get move the node to the front?**
It records that the entry was just used, so it's the last to be evicted.

**2. What must a removal always update?**
Every structure that mentions the key: both the map and the list.

## 3
### Policy: eviction behind an interface

LRU is one answer to "what should we forget?", not the only one. The caption: *"LRU, LFU and FIFO implement the same three calls, each in constant time."* Because the right choice depends on **how the cache is used**, make the policy a replaceable part.

### Three common policies

| Policy | Evicts | Good when | Bad when |
|---|---|---|---|
| **FIFO** (first in, first out) | The oldest *inserted* | Simple, predictable | A hot item inserted early gets evicted though used constantly |
| **LRU** | The least recently *used* | Access has "recency": what was used lately will be again | A one-off scan through lots of keys flushes the useful ones |
| **LFU** (least frequently used) | The one used the *fewest times* | A stable set of popular items | Old favourites that are no longer used stay forever (needs ageing) |

A few examples: a web page cache for yesterday's trending articles suits LRU; a cache of country names that are all looked up equally might use FIFO; a product catalogue with a small number of best-sellers suits LFU.

### The interface: three calls

```python
class EvictionPolicy(ABC, Generic[K]):
    @abstractmethod
    def on_access(self, key: K) -> None: ...       # called after a hit
    @abstractmethod
    def on_insert(self, key: K) -> None: ...       # called after adding a key
    @abstractmethod
    def on_remove(self, key: K) -> None: ...       # called when a key leaves for any reason
    @abstractmethod
    def victim(self) -> K: ...                     # which key to evict now
```

The policy answers four small questions (a hit happened, a key was added, a key left, who should go?), and every one of them must be **O(1)**.

The cache itself keeps the map from key to value; the **policy keeps only the ordering information** about keys. The cache tells it what happened; the policy answers "who goes?":

```python
class Cache:
    def get(self, key):
        entry = self._data.get(key)
        if entry is None or entry.expired():
            self._stats.miss(); return None
        self._policy.on_access(key)
        self._stats.hit()
        return entry.value

    def put(self, key, value, ttl=None):
        is_new = key not in self._data
        self._data[key] = Entry(value, self._deadline(ttl))
        if is_new:
            self._policy.on_insert(key)
            while len(self._data) > self._capacity:
                victim = self._policy.victim()
                self._remove(victim)              # also calls policy.on_remove(victim)
                self._stats.eviction()
        else:
            self._policy.on_access(key)
```

Now `Cache` doesn't know whether it is LRU or LFU. A new policy is a new class.

### LRU as a policy

```python
class LruPolicy(EvictionPolicy):
    def __init__(self): self._order = OrderedDict()
    def on_access(self, key): self._order.move_to_end(key)
    def on_insert(self, key): self._order[key] = None
    def on_remove(self, key): self._order.pop(key, None)
    def victim(self):         return next(iter(self._order))     # the oldest
```

### FIFO as a policy

```python
class FifoPolicy(EvictionPolicy):
    def __init__(self): self._order = OrderedDict()
    def on_access(self, key): pass                       # recency doesn't matter
    def on_insert(self, key): self._order[key] = None
    def on_remove(self, key): self._order.pop(key, None)
    def victim(self):         return next(iter(self._order))
```

Same structure; the only difference is that `on_access` does nothing. That small difference is the whole policy.

### LFU in O(1)

LFU needs frequency counts, and the naive version (find the minimum count) is O(n). The classic O(1) design uses:

- `key → freq` (a dictionary)
- `freq → ordered set of keys with that frequency` (a dictionary of ordered dictionaries)
- `min_freq` (the smallest frequency currently present)

```python
class LfuPolicy(EvictionPolicy):
    def __init__(self):
        self._freq: dict = {}                        # key → count
        self._buckets: dict = defaultdict(OrderedDict)   # count → keys, oldest first
        self._min = 0

    def on_insert(self, key):
        self._freq[key] = 1
        self._buckets[1][key] = None
        self._min = 1

    def on_access(self, key):
        f = self._freq[key]
        del self._buckets[f][key]
        if not self._buckets[f] and self._min == f:
            self._min += 1                           # that bucket emptied; minimum moves up
        self._freq[key] = f + 1
        self._buckets[f + 1][key] = None

    def on_remove(self, key):
        f = self._freq.pop(key)
        del self._buckets[f][key]

    def victim(self):
        return next(iter(self._buckets[self._min])) # oldest key among the least-used
```

Trace: capacity 2. `put A, put B` (both count 1). `get A` → A has count 2, B count 1, `min = 1`. `put C`: over capacity → victim is the oldest in bucket 1 = **B**. C enters with count 1. (A, used twice, survives.) **Ties** among equal counts break by age (oldest first): a policy decision, spelled out in the code.

Caveat for LFU: an item that was hot last week but is dead now keeps a high count and may never be evicted. Real caches **age** counts (halve them periodically) or use **TinyLFU** with a small admission filter; mention it.

### Choosing and plugging in

```python
cache = Cache(capacity=10_000, policy=LruPolicy())
cache = Cache(capacity=10_000, policy=LfuPolicy())
```

A simple way to choose: **measure the hit rate** (step 7) on real traffic with each policy, and pick the best. That's the benefit of the interface: you can try them in an A/B test by changing one line.

### Reading the diagram

A fourth box, `EvictionPolicy`, joins (`api>pol`). **The cache tells the policy what happened and asks it who should go.** Say which method of `LruPolicy` differs from `FifoPolicy`, and in what way.

### What an interviewer will push on

*"Support multiple eviction policies."* "An EvictionPolicy interface with callbacks for access, insert and remove, and a victim query, each O(1). The cache holds the data and delegates ordering to the policy. LRU is an ordered dict where access moves a key to the end, FIFO ignores access, and LFU keeps frequency buckets with a tracked minimum."

*"When would you choose LFU over LRU?"* "When popularity is stable, so a small set of items stays hot, and a scan of one-off keys shouldn't flush them. I'd add ageing so formerly popular items can eventually be evicted."

> **New words**
> - **FIFO:** first in, first out.
> - **LFU (least frequently used):** evict the entry with the fewest accesses.
> - **Frequency bucket:** a group of keys sharing the same access count.
> - **Ageing:** reducing old counts so past popularity fades.
> - **Admission filter:** a gate deciding whether a new item deserves a slot.
> - **Scan pollution:** a one-off sweep of keys that evicts useful ones.

### Check yourself

**1. What makes FIFO different from LRU in code?**
FIFO's `on_access` does nothing, so recency never changes the order.

**2. How does the LFU policy find its victim in O(1)?**
It keeps a `min_freq` and takes the oldest key from that frequency's bucket.

## 4
### Expiry: two ways to notice

Even a well-sized cache serves a wrong answer if the data changed underneath. The caption: *"Checking on read is exact but leaves dead entries in memory; a periodic sweep reclaims them. Use both."* Entries get a **deadline** (time to live), and the question is *how do we notice a deadline has passed?*

### The entry

```python
@dataclass
class Entry:
    value: object
    expires_at: float | None                # monotonic time, or None for "never"

    def expired(self, now=None) -> bool:
        return self.expires_at is not None and (now or time.monotonic()) >= self.expires_at
```

Use `time.monotonic()`, not `time.time()`. The wall clock can **jump** (a daylight-saving change, an NTP correction, someone changing the system time), which would make entries expire early or live forever. The monotonic clock only moves forward.

### Method 1: lazy expiry (check on read)

```python
def get(self, key):
    entry = self._data.get(key)
    if entry is None:
        return None
    if entry.expired():
        self._remove(key)                   # drop it now
        self._stats.expiry()
        return None                         # counts as a miss
    ...
```

**Pros:** exact: you never serve an expired value. No background thread. Zero cost for entries nobody reads.
**Cons:** an expired entry nobody asks for again **stays in memory** forever (or until eviction pushes it out). If you cache a million entries with a one-hour TTL and traffic stops, they all sit there.

### Method 2: active sweep (periodic cleanup)

A background task walks entries and removes the expired ones:

```python
def _sweep(self):
    now = time.monotonic()
    with self._lock:
        dead = [k for k, e in self._data.items() if e.expired(now)]
        for k in dead:
            self._remove(k)
```

**Pros:** reclaims memory even for entries nobody touches.
**Cons:** a full scan is O(n) and holds the lock for that long; a **stale window** exists between sweeps, so on its own it may serve an expired value (hence we still check on read).

### Use both

The caption's advice: **lazy check on read for correctness, sweep for memory.** Read-time checks guarantee no stale answer; the sweep guarantees that dead entries don't pile up.

### Making the sweep cheap

Scanning everything is wasteful. Two standard improvements:

1. **A min-heap of deadlines:** push `(expires_at, key)` on every put with a TTL. The sweep pops while the top is due (O(log n) each) and only touches expired items, not the whole cache. Entries that were updated or removed leave **stale heap items**; when popped, compare with the entry's current deadline and skip if it doesn't match
2. **Sampling (the Redis approach):** each sweep checks a random sample of, say, 20 keys; if more than 25% were expired, repeat. It keeps memory bounded on average with tiny, bounded pauses

```python
import heapq

def put(self, key, value, ttl=None):
    ...
    if ttl is not None:
        deadline = time.monotonic() + ttl
        entry = Entry(value, deadline)
        heapq.heappush(self._deadlines, (deadline, key))

def _sweep(self):
    now = time.monotonic()
    with self._lock:
        while self._deadlines and self._deadlines[0][0] <= now:
            deadline, key = heapq.heappop(self._deadlines)
            e = self._data.get(key)
            if e and e.expires_at == deadline:       # not replaced since
                self._remove(key)
```

### Trace

```
t=0   put("a", 1, ttl=10)  deadline 10;  put("b", 2, ttl=5)  deadline 5.   heap: (5,b) (10,a)
t=6   sweep: top (5,b) ≤ 6 → pop, remove b.   top (10,a) > 6 → stop.        cache: {a}
t=7   put("a", 9, ttl=10)  new deadline 17.  heap: (10,a) (17,a)            (the (10,a) item is now stale)
t=11  sweep: top (10,a) ≤ 11 → pop; entry a has expires_at 17 ≠ 10 → skip.   cache: {a} stays ✓
```

### Choosing TTL values

A TTL is a **freshness budget**: how long can the data be wrong and still acceptable? A price on a product page might tolerate 1 minute; a user's display name, 10 minutes; a country list, 24 hours. Pick TTLs from the business tolerance, not a round number.

**Jitter:** if you cache 10,000 entries at the same moment with TTL = 60 s, they all expire together and the source gets 10,000 loads at once. Add random jitter (TTL × 0.9 to 1.1) to spread expiry out.

### Time in tests

Hard-coding `time.monotonic()` makes tests slow ("sleep 61 seconds"). Inject a **clock**: `Cache(clock=time.monotonic)`; tests pass a fake that they advance by hand.

### Reading the diagram

A fifth box, `expiry`, hangs off `entries` (`map>exp`). **Expiry belongs to the entries, not to the policy:** the policy decides who goes when full, expiry decides who is no longer valid. Say which of the two mechanisms guarantees an expired value is never returned.

### What an interviewer will push on

*"How do you implement TTL?"* "Each entry stores a deadline from a monotonic clock. On read I check it and drop the entry if expired, which is exact. A background sweep reclaims entries nobody reads, ideally using a min-heap of deadlines or random sampling so it doesn't scan everything under the lock."

*"Why a monotonic clock?"* "The wall clock can jump, which would expire entries too early or too late. A monotonic clock only moves forward."

*"What is jitter for?"* "If many entries are created together they'd all expire together and hammer the source. Randomising the TTL a little spreads the reloads."

> **New words**
> - **Lazy expiry:** checking a deadline only when the entry is read.
> - **Sweep:** a periodic background cleanup.
> - **Monotonic clock:** a clock that never goes backwards.
> - **Jitter:** a small random variation.
> - **Stale heap item:** a queue entry that no longer matches the current data.
> - **Freshness budget:** how out of date the data is allowed to be.

### Check yourself

**1. Which expiry method guarantees correctness, and which reclaims memory?**
Checking on read guarantees correctness; the periodic sweep reclaims memory.

**2. Why add jitter to TTLs?**
So entries created together don't all expire and reload at the same instant.

## 5
### Loading: the stampede

`get_or_load` looks innocent:

```python
def get_or_load(self, key, loader):
    value = self.get(key)
    if value is None:
        value = loader(key)
        self.put(key, value)
    return value
```

Now picture a popular key: the home page's product list, requested **1,000 times per second**. Its entry expires. In the next few milliseconds, hundreds of threads call `get_or_load`, all see a miss, and all run `loader`: **hundreds of identical, slow database queries** at once. The database slows under the load, which makes each load slower, which keeps the key missing longer: a feedback loop that can take a service down. This is the **cache stampede** (also called thundering herd or dogpile). The caption: *"A popular key expires and a thousand threads query the source. Keep one in-flight load per key and share its result."*

### The fix: single flight

Allow **one** thread to load a given key; everyone else who wants the same key **waits for that result** instead of loading it themselves. This is called **single flight** or request coalescing.

```python
import threading
from concurrent.futures import Future

class Cache:
    def __init__(self, ...):
        self._lock = threading.Lock()
        self._inflight: dict = {}                       # key → Future

    def get_or_load(self, key, loader):
        with self._lock:
            value = self._get_locked(key)
            if value is not None:
                return value
            fut = self._inflight.get(key)
            leader = fut is None
            if leader:
                fut = Future()
                self._inflight[key] = fut               # I will load it

        if not leader:
            return fut.result()                         # wait for the leader (outside the lock)

        try:
            value = loader(key)                         # slow work: lock NOT held
        except Exception as e:
            with self._lock:
                del self._inflight[key]
            fut.set_exception(e)                        # waiters see the same error
            raise
        with self._lock:
            self._put_locked(key, value)
            del self._inflight[key]
        fut.set_result(value)
        return value
```

Walk through with 1,000 threads asking for key K at once: the first takes the lock, sees a miss, finds no in-flight load, becomes the **leader**, registers a `Future`, releases the lock, and loads. The other 999 take the lock briefly, see the in-flight `Future`, release the lock, and block on `fut.result()`. When the leader finishes it stores the value, removes the in-flight record and completes the `Future`: **all 999 waiters wake with the same value.** One database query served 1,000 callers.

### The callout: never hold the cache lock while loading

*"Never hold the cache lock while loading."* In the code above, `loader(key)` runs **outside** `with self._lock`. Why it matters: if the lock were held during a two-second database call, **every other operation on the entire cache**, hits on unrelated keys included, would wait two seconds. A slow load on one key would freeze the whole cache. By holding the lock only for the quick bookkeeping, and doing the slow work outside, contention stays tiny.

Related rule: *never call user-supplied code while holding your lock.* `loader` could be slow, could throw, or could even call back into the cache (a deadlock if the lock is non-reentrant).

### Errors and timeouts

- **Loader throws:** all waiters should receive the same exception (as above), and the in-flight record must be **removed** so the next call can retry. Otherwise a failed load would poison the key forever
- **Negative caching:** if the source says "not found", cache that for a short TTL too, or a request for a nonexistent key hits the source every time. Distinguish "not found" (cacheable briefly) from "error" (not cacheable)
- **Waiters' timeout:** `fut.result(timeout=5)` so a stuck leader doesn't hang everyone indefinitely
- **Leader dies:** a thread killed mid-load must still clear the in-flight entry; use `try/finally`

### Other stampede defences

| Technique | Idea |
|---|---|
| **Single flight** (above) | One load per key at a time |
| **Stale-while-revalidate** | Serve the slightly stale value immediately while one thread refreshes it in the background |
| **Early refresh (probabilistic)** | Refresh a little *before* expiry, with randomness, so the entry never goes missing |
| **TTL jitter** | Spread expiry times (step 4) |
| **Warm-up** | Preload hot keys at start-up |

Stale-while-revalidate is especially good for latency: nobody waits for the load except the single refresher.

### Trace with a timeline

```
t=0.000  T1 get_or_load(K): miss, becomes leader, starts loader (takes 2 s)
t=0.001  T2 get_or_load(K): miss, in-flight found → waits
t=0.001  T3 ... T1000      : same → wait
t=2.000  T1 stores value, completes Future
t=2.000  T2..T1000 wake up with the value
Source queries: 1.     Without single flight: 1000.
```

### Reading the diagram

New boxes `loader` and `source` appear, connected via `api>load` and `load>src`. **Only the leader's call travels the `load>src` arrow; waiters share its result.** Say what would happen to the cache's other keys if the lock were held through that arrow.

### What an interviewer will push on

*"A popular key expires and a thousand threads miss at once. What happens?"* "A stampede: all of them hit the source. I keep a map of in-flight loads per key. The first thread becomes the leader and loads; the others wait on its Future and share the result, so the source is hit once. The load runs outside the cache lock so other keys aren't blocked."

*"What if the loader fails?"* "The leader propagates the error to the waiters, removes the in-flight record so the next call can retry, and I'd avoid caching errors, though I'd cache a clean 'not found' briefly."

> **New words**
> - **Cache stampede (thundering herd):** many callers loading the same missing key at once.
> - **Single flight:** allowing only one in-progress load per key.
> - **Future:** an object representing a result that will arrive later.
> - **Leader:** the thread that performs the shared load.
> - **Negative caching:** caching "not found" answers.
> - **Stale-while-revalidate:** serving an old value while refreshing in the background.

### Check yourself

**1. Why must `loader(key)` run outside the lock?**
Otherwise a slow load would block every other cache operation.

**2. What do the waiting threads receive when the leader's load fails?**
The same exception, and the in-flight record is cleared so the next call can retry.

## 6
### Threads: correct first, then fast

The cache is shared by many threads, so every structure we've built, the map, the order, the deadlines and the in-flight table, can be corrupted by simultaneous changes. The caption: *"One lock is fine until it is not. Sharding by hash divides contention, at the cost of per-shard rather than global order."*

### Why even `get` needs the lock

It's tempting to think reads are safe. They aren't: in an LRU cache a **get changes state**, because it moves the node to the front. Two threads doing `get` at once could corrupt the linked list (both unlink and relink the same neighbours). So *every* operation takes the lock.

```python
class Cache:
    def __init__(self, ...):
        self._lock = threading.RLock()        # or Lock; see below

    def get(self, key):
        with self._lock:
            ...
```

One lock around the whole cache is **correct and simple**. The first principle: *get it correct, then make it fast, and only if you can measure that it's slow.*

### What the lock costs

A cache operation takes about a microsecond. A single lock then allows roughly a million operations per second **if only one thread runs at a time**. With 32 busy threads, they spend much of their time waiting for each other (**contention**); throughput stops scaling with cores. For most services this is fine. When profiling shows threads parked on the cache lock, step up.

### Sharding by key hash

Split the cache into N independent **shards**, each with its own lock, map and policy. A key goes to shard `hash(key) % N`:

```python
class ShardedCache:
    def __init__(self, capacity, shards=16, policy_factory=LruPolicy):
        per = max(1, capacity // shards)
        self._shards = [Cache(per, policy_factory()) for _ in range(shards)]

    def _shard(self, key) -> Cache:
        return self._shards[hash(key) % len(self._shards)]

    def get(self, key):                  return self._shard(key).get(key)
    def put(self, key, value, ttl=None): self._shard(key).put(key, value, ttl)
    def get_or_load(self, key, loader):  return self._shard(key).get_or_load(key, loader)
```

Sixteen threads working on different keys will usually hit **different shards** and never wait for each other. Contention drops roughly by a factor of N (with a good hash and no one hot key).

### The cost the caption names

*"at the cost of per-shard rather than global order."* Each shard evicts according to **its own** recency list. The cache as a whole no longer evicts the *globally* least recently used entry:

```
Shard 0 holds a very recent key at the back of its list...
Shard 1 holds a very old one, but shard 1 isn't full, so nothing is evicted from it.
Shard 0, over its own capacity, evicts a key that is newer than shard 1's oldest.
```

Is that bad? Usually not: with many keys and a good hash, shards are statistically balanced, and the **hit rate** is nearly the same as a global LRU. But say it plainly: sharded LRU is *approximate*. Other consequences:

- **Capacity is divided:** a hot shard can evict while others have space, so effective capacity is slightly lower
- **Hot keys:** one very popular key lives on one shard, so sharding doesn't help that key; replicate it or add a near-cache
- **Cross-shard operations** (clear all, stats totals) must visit every shard

### Other ways to reduce contention

| Technique | Idea | Trade-off |
|---|---|---|
| **Sharding** | Several locks | Approximate global order |
| **Read-write lock** | Many readers at once | LRU's `get` mutates, so it needs the write lock unless recency is recorded cheaply |
| **Deferred recency updates** | `get` appends the key to a small buffer; a background thread applies the reorderings in batches (Caffeine's approach) | Slightly delayed recency, much higher read throughput |
| **Lock-free structures** | Atomic operations | Hard to get right; rarely worth it in an interview |
| **Per-thread near cache** | Small thread-local cache in front | Staleness |

The "deferred recency" idea is how high-performance caches such as Java's Caffeine get their speed: reads only touch the map (concurrent) and write a note into a ring buffer; a maintenance task replays the notes.

### Deadlocks and re-entrancy

If `get_or_load` calls the user's `loader`, and that loader calls the same cache (a nested lookup), a non-reentrant lock **deadlocks**. Two safeguards: never call user code under the lock (step 5), and use `RLock` if you must allow re-entry. Also never hold two locks in different orders (shard A then shard B in one place, B then A in another).

### How to test thread safety

```python
def test_concurrent_access_keeps_invariants():
    cache = Cache(capacity=100, policy=LruPolicy())
    def worker(seed):
        rnd = random.Random(seed)
        for _ in range(20_000):
            k = rnd.randrange(300)
            if rnd.random() < 0.5: cache.put(k, k)
            else:                  cache.get(k)
    threads = [threading.Thread(target=worker, args=(i,)) for i in range(16)]
    [t.start() for t in threads]; [t.join() for t in threads]
    assert len(cache) <= 100
    cache.check_invariants()          # map and policy list contain the same keys
```

A `check_invariants` method (map keys equal policy keys, size ≤ capacity) catches silent corruption that a plain run would not.

### Reading the diagram

The diagram still shows the same boxes as step 5. **Read the `Cache` box now as N copies**, each owning its own entries, policy, expiry and in-flight table. Say which part of sharding is the reason a hit rate may differ slightly from a single global LRU.

### What an interviewer will push on

*"Is your cache thread safe? How would you make it scale?"* "I start with one lock around each operation, since even `get` mutates the recency order. If profiling shows contention, I shard by key hash so different keys use different locks, accepting that eviction order becomes per-shard. For higher read throughput I could record recency in a buffer and apply it in batches."

*"What's the downside of sharding?"* "Eviction is no longer globally ordered, so the hit rate is close to, but not exactly, that of a single LRU, capacity is split among shards, and a single hot key still lives on one shard."

> **New words**
> - **Contention:** threads waiting for the same lock.
> - **Shard:** one independent partition of the cache with its own lock.
> - **Re-entrant lock (`RLock`):** a lock the same thread can acquire again.
> - **Deadlock:** threads waiting on each other forever.
> - **Read-write lock:** a lock allowing many readers or one writer.
> - **Invariant check:** a test that internal structures agree.

### Check yourself

**1. Why does even `get` need the lock in an LRU cache?**
It reorders the recency list, so concurrent gets could corrupt it.

**2. What does sharding give up?**
A single global eviction order: each shard evicts independently, so the policy is approximate.

## 7
### Operate: numbers to expose

A cache that works in tests may silently help nobody in production, or quietly hurt. The caption: *"Hits, misses, evictions, load time and errors. A cache with no hit rate is a guess."* Observability is a **feature of the library**, not an afterthought.

### What to count

```python
@dataclass
class CacheStats:
    hits: int = 0
    misses: int = 0
    evictions: int = 0          # removed because the cache was full
    expirations: int = 0        # removed because the TTL passed
    invalidations: int = 0
    loads: int = 0              # loader calls
    load_failures: int = 0
    total_load_seconds: float = 0.0
    size: int = 0               # current entries (gauge)

    @property
    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return self.hits / total if total else 0.0

    @property
    def avg_load_ms(self) -> float:
        return 1000 * self.total_load_seconds / self.loads if self.loads else 0.0
```

Update them inside the same critical sections as the operations (or use per-thread counters summed on read, which avoids a hot lock for counting).

### Reading the numbers

| Symptom | What it suggests | What to try |
|---|---|---|
| **Low hit rate** | Cache too small, TTL too short, keys too varied, or the wrong policy | Raise capacity, extend TTL, test LFU vs LRU |
| **High evictions, low hit rate** | Working set bigger than the cache | More memory, or cache fewer/shorter things |
| **High expirations** | TTL shorter than reuse interval | Lengthen TTL if freshness allows |
| **High load time** | The source is slow | Single flight is working? Add stale-while-revalidate |
| **Load failures rising** | Source trouble | Circuit breaker, serve stale |
| **Many invalidations with high miss rate** | Invalidating too eagerly | Narrow the invalidation |

**Example:** a cache of 5,000 product entries serves 1,000,000 requests: 920,000 hits and 80,000 misses. Hit rate = 920,000 / 1,000,000 = **92%**. If each miss costs 20 ms at the database and each hit 0.05 ms, average latency is `0.92 × 0.05 + 0.08 × 20 = 0.046 + 1.6 = 1.65 ms`, versus **20 ms** without a cache: about 12× faster. Raising the hit rate to 96% would give `0.048 + 0.8 = 0.85 ms`, halving the average. **Each point of hit rate matters most when misses are expensive.**

### Expose, don't just collect

- A `stats()` method for debugging
- **Metrics** pushed or scraped (Prometheus counters and gauges) with a **cache name** label so many caches are distinguishable
- **Sampled logs** for slow loads (log the key, not the value)
- A way to **dump keys** (carefully, since values may hold personal data)
- Optional hooks: `on_evict(key, value, reason)` so callers can release resources or audit

Be careful with **high-cardinality labels**: never put the key itself in a metric label, as millions of unique values would break the monitoring system.

### The callout: what if the source is down?

*"Say what happens when the source is down: serve stale within a bound, or fail? Make it configurable."* A cache sits between callers and a source that can fail. When the loader throws, options:

| Mode | Behaviour | When it suits |
|---|---|---|
| **Fail** | Propagate the error | Correctness is critical (balances, permissions) |
| **Serve stale** | Return the expired value, within a maximum staleness (say 10 min) | Availability matters more than freshness (product listings) |
| **Serve default** | Return a fallback | Non-essential features |
| **Circuit breaker** | After N failures stop calling the source for a cool-down | Protect an already-struggling source |

```python
Cache(capacity=10_000,
      ttl=60,
      stale_if_error=600,          # keep expired entries up to 10 more minutes for emergencies
      on_error="serve_stale")      # or "fail"
```

To support "serve stale", expiry must **not** delete the entry immediately; it marks it *stale* and keeps it until `ttl + stale_if_error`. It is configurable because the right answer is a **business decision**: stale prices can be harmless on a catalogue page and disastrous at checkout.

### Capacity planning from the stats

A cheap experiment: log the key access sequence for a day, then **replay it** against caches of different sizes and policies in a simulator and plot hit rate against size. The "knee" of the curve, where adding memory stops helping much, is the sensible capacity. The same idea as the elevator lesson's simulator: measure, don't guess.

### Other operational concerns

- **Memory accounting:** with a weigher, expose total weight; alert near the limit
- **Warm-up:** after a restart the cache is empty and the source gets a burst; consider preloading hot keys or ramping traffic
- **Cache poisoning:** a bad value cached for an hour keeps serving the bad value; give operators an `invalidate_all()` and per-key `invalidate`
- **Privacy:** a cache can hold personal data; set TTLs and avoid logging values
- **Versioned keys:** include a schema version in the key (`"product:v3:42"`) so a deployment that changes the stored shape doesn't read old shapes

### A tidy summary of the design

```
Cache API:  get / put(ttl) / invalidate / get_or_load / stats
 ├─ entries     dict key → Entry(value, expires_at)
 ├─ EvictionPolicy   LRU / LFU / FIFO, O(1) callbacks
 ├─ expiry      lazy check on read + heap-driven sweep, monotonic clock, jitter
 ├─ loader      single flight per key (Future); never under the lock
 ├─ concurrency one lock, then shards by hash
 └─ stats       hits, misses, evictions, expirations, load time, errors
```

### The whole answer, in one minute

> "I'd start from the API: get, put with a TTL, invalidate and get_or_load, and say whether capacity counts entries or bytes. Storage is a hash map plus a recency structure kept in step, a map and a doubly linked list for O(1) LRU. Eviction sits behind an interface with access, insert, remove and victim, so LRU, LFU and FIFO are interchangeable, each O(1). Expiry is a deadline on a monotonic clock, checked on read for exactness and swept in the background to free memory, with jitter so entries don't expire together. For get_or_load I keep one in-flight load per key and share its result, run outside the lock, so a popular key's expiry causes one source query, not a thousand. Thread safety starts with one lock, since even get mutates order, and moves to sharding by hash if contention shows, accepting per-shard eviction order. I'd expose hits, misses, evictions, load time and errors, and make the behaviour when the source is down configurable between failing and serving stale within a bound."

### Reading the diagram

The final diagram adds a `stats` box connected from the API (`api>st`). **Every other box can report into it**: the policy counts evictions, expiry counts expirations, the loader counts loads and failures. Say which two numbers you'd compute the hit rate from, and what you'd change if it came out at 40%.

### What an interviewer will push on

*"How do you know the cache is working?"* "By exposing hits, misses, evictions, expirations, load time and failures, and watching the hit rate. A cache with no hit rate is a guess. A low hit rate with many evictions says the working set is bigger than the cache."

*"What should happen when the data source is down?"* "It should be configurable: fail for correctness-critical data, or serve a stale entry within a maximum staleness for availability. That means keeping expired entries a little longer, and a circuit breaker can stop hammering a struggling source."

*"How would you choose the capacity?"* "Record real key accesses and replay them in a simulator at different sizes and policies, then pick the size where the hit-rate curve flattens."

> **New words**
> - **Hit rate:** hits divided by hits plus misses.
> - **Gauge vs counter:** a value that goes up and down vs one that only increases.
> - **Circuit breaker:** stops calling a failing service for a cool-down period.
> - **Stale-if-error:** serve an old value when the source fails.
> - **Cardinality:** the number of distinct label values in metrics.
> - **Warm-up:** filling an empty cache before or after start.
> - **Working set:** the set of keys actively in use.

### Check yourself

**1. A cache has 920,000 hits and 80,000 misses. What is the hit rate?**
92%.

**2. What must expiry do differently to support "serve stale on error"?**
Mark entries stale and keep them for an extra period instead of deleting them at the deadline.

**3. Why must a metric label never contain the cache key?**
Millions of unique values (high cardinality) would overload the monitoring system.
