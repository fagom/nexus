---
title: Locks and atomic values
level: advanced
minutes: 12
summary: Shared data needs an agreement about who may go in. The mutex is the simple answer, and nearly always the right one. Plus the tools for the remaining cases.
outcomes:
  - Protect data with Mutex and RWMutex without getting stuck
  - Use Once, atomic and singleflight where they fit
  - Explain why "it's only a read" isn't safe
key_points:
  - Every access needs the lock, reading as well.
  - Hold it for a short time, and never during a network call.
  - The lock stands directly above the fields that it protects.
  - Atomics are for a single number. As soon as two belong together, take a mutex.
references:
  - {kind: docs, title: The Go Memory Model, url: "https://go.dev/ref/mem", source: The Go team, minutes: 18, why: "What's guaranteed and what isn't. Its introduction contains the best advice, don't be clever."}
  - {kind: article, title: "100 Go Mistakes and How to Avoid Them", url: "https://100go.co/", source: Teiva Harsanyi, minutes: 86, why: "The chapters on concurrency, numbers 55 to 74."}
  - {kind: docs, title: Uber Go Style Guide, url: "https://github.com/uber-go/guide/blob/master/style.md", source: Uber, why: "Practical rules for mutexes and atomics from a very large code base."}
interview:
  - q: When is an RWMutex worth it?
    level: advanced
    a: When there's a great deal of reading, little writing and the lock's held for long enough. An RWMutex costs more to manage than an ordinary one, so with very short sections it can even be slower. I begin with a Mutex and measure. If reading dominates completely, an atomic pointer to an unchangeable copy is often better still.
  - q: How do you prevent deadlocks with several locks?
    level: intermediate
    a: Always take them in the same order, for accounts for instance by ID. Hold them for a short time, and call no foreign code while holding one, because it might want a lock itself. Best of all is not to need two at the same time.
---
One bathroom, four people. The bolt on the door is the whole solution. It works as long as **everyone** uses it. If one person thinks "I'm only fetching my toothbrush, I don't need to lock", it's no longer any use to anybody.

## Why a counter isn't simple

`n++` looks like one step. There are three: read, add, write.

:::slides
title: One gets lost
frames:
  - title: Both read
    text: "Goroutines A and B read n = 5 at the same time."
    viz:
      - type: table
        cols: [n, A has, B has]
        cells: [[5, 5, 5]]
        tones: {"0,1": blue, "0,2": violet}
  - title: Both add
    text: "Each has 6 in its hand. Neither knows of the other."
    viz:
      - type: table
        cols: [n, A has, B has]
        cells: [[5, 6, 6]]
        tones: {"0,1": blue, "0,2": violet}
  - title: Both write
    text: "n is 6. Two have counted, and one has disappeared."
    viz:
      - type: table
        cols: [n, A has, B has]
        cells: [[6, 6, 6]]
        tones: {"0,0": bad}
:::

I tried it: 1,000 goroutines, each counting to 1,000. It should've been a million. Out came **121,547**. And with every run a different number.

## Mutex

```go
type Stock struct {
	mu    sync.Mutex       // protects what's below it
	count map[string]int
}

func (s *Stock) Take(name string) bool {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.count[name] == 0 {
		return false
	}
	s.count[name]--
	return true
}
```

Checking **and** taking are under the same lock. If they were two methods, `Has()` and `Take()`, each safe in itself, someone else could get the last tin between the two. A lock protects a **connection**, and not just a variable.

:::cards
title: Four rules
items:
  - {front: "Lock for reading too", back: "Reading without a lock while another writes is a data race. With a map it even ends the program."}
  - {front: "Hold it briefly", back: "No HTTP call, no database, no log to a slow disk. Everyone else is waiting."}
  - {front: "Don't call yourself", back: "Go's mutex isn't re-entrant. If a method holding the lock calls another that also locks, it waits for itself, for ever."}
  - {front: "Don't copy it", back: "A copied lock protects nothing. Pointer receivers, and go vet checks it."}
:::

## Read a lot, write rarely

`sync.RWMutex` lets any number in to **read** (`RLock`), or one alone to write. Sounds like a free gain, but managing it costs more itself. With very short sections an ordinary mutex is often just as good. Measure it.

For settings that change once an hour and are read a million times, there's something better: put a **finished, unchangeable copy** behind an atomic pointer.

```go
var config atomic.Pointer[Config]

config.Store(newConfig)       // exchange, all at once
c := config.Load()            // read, without waiting
```

Nobody changes the old one. Whoever still has it finishes reading in peace.

## Atomic values

:::bars
title: Counting with 8 goroutines at once
unit: " ns"
caption: "Per step, on 8 cores. All of them want the same place in memory, so both have to queue. The mutex also has to put goroutines to sleep and wake them."
items:
  - {label: sync.Mutex, value: 93}
  - {label: atomic.Int64, value: 24}
:::

`atomic.Int64` is ideal for counters. But only for **one** value. "Total and number" for an average can't be kept consistent with two atomics: between the two, someone reads a combination that never existed. As soon as two things belong together, take a mutex.

## The rest of the toolbox

:::compare
tabs:
  - label: Once
    text: |
      Exactly once, however many ask at the same time:

      ```go
      var loadRates = sync.OnceValue(func() Rates { ... })

      r := loadRates()   // the first one loads, the others wait
      ```
  - label: singleflight
    text: |
      A popular entry in the cache has expired, and 500 requests want it at once. Without protection: 500 database queries. With `golang.org/x/sync/singleflight`, **one** goes, and all of them get its result.

      ```go
      v, err, _ := group.Do(key, func() (any, error) { return load(key) })
      ```
  - label: Pool
    text: |
      `sync.Pool` lends out used buffers, so that not every request creates new ones. Only worth it for large ones in hot places. In my test with small buffers it brought just 13 percent.

      Anything in it can disappear at any time. So it isn't for connections.
  - label: sync.Map
    text: |
      For two cases: keys that are written once and then only read, or goroutines that each work on different keys. For all the others: a map and a mutex.
:::

:::sort
prompt: What fits?
buckets: [Mutex, atomic, OnceValue, singleflight]
items:
  - {text: "Number of requests, for the metrics", into: atomic, why: "A single number."}
  - {text: "Transfer money between two accounts in memory", into: Mutex, why: "Two values that belong together."}
  - {text: "Load a table at first use", into: OnceValue, why: "Once, and everybody waits for it."}
  - {text: "1,000 users ask for the same expired price", into: singleflight, why: "One fetches, and the others share."}
:::

:::quiz
questions:
  - q: "Method A holds the mutex and calls method B, which also locks it. What happens?"
    options: ["It works, it's the same goroutine", "It waits for itself for ever", "B skips the lock", "The compiler refuses"]
    answer: 2
    why: Usual solution, an inner method without a lock, by convention with a suffix such as takeLocked.
  - q: "`if stock.Has(\"Assam\") { stock.Take(\"Assam\") }`. Both methods lock properly. What's wrong?"
    options: ["Nothing", "Has is too slow", "Locking twice isn't allowed", "Another one can get in between the two"]
    answer: 4
    why: Checking and acting have to be under the same lock. So a single method that does both.
  - q: "What's a data race with one that writes and one that only reads?"
    options: ["Without synchronisation, it's one too", "Not one, reading's harmless", "Only with maps", "Only on several cores"]
    answer: 1
    why: The reader can see half-finished or outdated things, and the compiler may reorder.
:::

:::read
title: The Go Memory Model
url: https://go.dev/ref/mem
source: The Go team
minutes: 18
why: "At least the introduction and the section on incorrect synchronisation. That's where the clever tricks are that don't work."
:::

:::think
prompt: |
  A cache with a mutex: `Get` locks, looks, and if there's nothing there, loads it from the database, stores it and unlocks. That's correct. Why does the whole service still stand still when a single entry is slow to load?
answer: |
  Because the lock's held **during the database query**. Everyone who needs the cache waits, even for quite different entries that have been there for ages. Better: lock, look, **unlock**. If it's missing, load it without a lock, then lock again and store it. The price: two may load the same thing at the same time. Usually that does no harm, and if it does, `singleflight` per key puts it right: then only those wait who want **this** entry. One thing remains to be decided: if someone changed the value in the database while you were loading, you'd store something old. That's why cache entries have an expiry time, even if you delete them on every change.
:::
