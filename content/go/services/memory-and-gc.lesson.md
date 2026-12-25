---
title: Memory and the garbage collector
level: advanced
minutes: 12
summary: Go clears away memory by itself, and with pauses of microseconds. You only have two knobs, and one of them belongs in every container.
outcomes:
  - Explain stack, heap and escape
  - Describe how the collector works while the program is running
  - Set GOMEMLIMIT and GOGC sensibly
key_points:
  - What stays in the function lies on the stack and costs nothing.
  - What outlives it escapes to the heap. The compiler decides, not you.
  - The effort depends on how much lives, and on how quickly you create something new.
  - In a container, set GOMEMLIMIT to about 90 percent of the limit.
references:
  - {kind: docs, title: A Guide to the Go Garbage Collector, url: "https://go.dev/doc/gc-guide", source: The Go team, minutes: 46, why: "The best text there is on it. With diagrams that you can drag about."}
  - {kind: article, title: The Green Tea Garbage Collector, url: "https://go.dev/blog/greenteagc", source: The Go blog, minutes: 24, why: "The new collector, standard since 1.26, explained very vividly."}
  - {kind: video, title: "Understanding Allocations: the Stack and the Heap", url: "https://www.youtube.com/watch?v=ZMZpH4yT7M0", source: "Jacob Walker, GopherCon SG", minutes: 22, why: "When something escapes, and when it doesn't. The clearest talk on it."}
interview:
  - q: How does Go's garbage collector work?
    level: advanced
    a: It marks and sweeps, alongside the running program. Beginning with the stacks and global variables it follows all pointers and marks what it can reach. Whatever isn't marked is free. A write barrier makes sure that nothing's overlooked if the program changes pointers in the meantime. Only for the beginning and the end does everything stop, usually for well under a millisecond.
  - q: Your Go service is killed by OOM in Kubernetes although the live heap is only half the limit. Why?
    level: advanced
    a: With GOGC=100 the heap may grow to double the live amount before the collector starts. On top come stacks and memory outside the heap. The runtime doesn't know the container's memory limit by itself. With GOMEMLIMIT a little below it, the collector works harder when it gets tight. If the live amount itself is close to the limit, only more memory or less data helps.
---
In a café you leave your cup on the table. Someone comes round now and then, looks at which tables are still occupied, and clears the rest away. You don't have to do anything, and hardly notice.

In C, everyone carries their own cup back. Whoever forgets fills up the café. Whoever clears somebody else's away too early makes enemies.

## Stack or heap?

Every goroutine has a **stack**, a pile on which each function puts its variables. When it ends, everything's gone at once. That costs practically nothing.

But what if something has to live longer?

```go
func val() P  { p := P{1, 2}; return p }     // copied, stays on the stack
func ptr() *P { p := P{1, 2}; return &p }    // the address goes out: onto the heap
```

```text
$ go build -gcflags=-m
esc.go:5:17: moved to heap: p
```

The compiler sees that `p` outlives the function, and puts it on the **heap**. It's called *escape*. The heap has to be cleared up later on.

:::bars
title: Returning a small struct
unit: " ns"
caption: "32 bytes. As a value, 0 allocations. As a pointer, one. So \"pointers save copying\" is wrong for small things."
items:
  - {label: As a value, value: 2.3}
  - {label: As a pointer, value: 7.2}
:::

Things also escape if you put them in an `any` or an interface, in a map, in a closure that goes on living, or send them over a channel. You don't have to know that by heart. Ask `-gcflags=-m` when a profile leads you there, and not before.

## How it's cleared up

:::slides
title: Marking and sweeping, with the shop open
nodes:
  r: gateway 0,1.6 Roots | stacks, globals
  a: doc 4.8,0 Basket
  b: doc 9.6,0 Tea
  c: doc 4.8,3.2 Old answer
  d: doc 9.6,3.2 Old buffer
frames:
  - title: Beginning with the roots
    text: "For a tiny moment everything stops. The collector notes where to begin: stacks and global variables."
    links: ["r -> a", "a -> b", "c -> d"]
    hot: [r]
  - title: Following the pointers
    text: "Then your program goes on, and the collector works **alongside**. What it reaches is alive. It uses about a quarter of the cores for it."
    links: ["r ~> a", "a ~> b"]
    hot: [a, b]
  - title: Not reached
    text: "Nobody points to the old answer any more. That it points to the buffer doesn't help either of them."
    links: ["r -> a", "a -> b", "c ..> d"]
    hot: [c, d]
  - title: Free again
    text: "Their space is used for new things. The living ones **aren't moved**, and so pointers always stay right."
    links: ["r -> a", "a -> b"]
:::

If a goroutine creates memory very quickly in the meantime, it has to **help** with the marking. That's often the real price: not the pause, but work taken from your requests.

Since 1.26 the collector has been called **Green Tea**. Instead of single objects, it looks at whole pages of memory, which suits the processor better. The Go team speaks of 10 to 40 percent less effort in programs that create a great deal.

## Two knobs

**GOGC** says how much the heap may grow before the next round. 100 (the default) means: by 100 percent of what was alive. With 50 MB alive, it starts at about 100 MB. I tried that with 50 MB of living data:

| GOGC | Rounds | Heap at most | Average pause |
|---|---|---|---|
| 50 | 24 | 82 MB | 25 µs |
| 100 | 13 | 104 MB | 36 µs |
| 200 | 6 | 130 MB | 40 µs |
| 400 | 3 | 251 MB | 52 µs |

So you're exchanging **memory for computing time**. And look at the pauses: millionths of a second. For ordinary services they're no longer a subject.

**GOMEMLIMIT** is a soft upper limit for everything the runtime uses. When it gets close, the collector works more often.

:::note
kind: tip
title: In every container
text: |
  Go doesn't know the container's memory limit by itself. (For CPU it does, since 1.25.) With a limit of 512 MB, therefore, set `GOMEMLIMIT=460MiB`. Otherwise it may happen that 280 MB are alive, the heap wants to grow to 560 before the next round, and the kernel kills it, although half was rubbish.
:::

But if the **living** data comes close to the limit, no knob helps. Then the collector runs without a break, and the service only clears up instead of working. (The runtime limits itself to half the CPU, so that it doesn't stand still completely.)

## Creating less

:::sort
prompt: Does that help the collector?
buckets: [Helps, Hardly or not at all]
items:
  - {text: "make([]T, 0, n) instead of growing", into: Helps, why: "One allocation instead of twenty."}
  - {text: "[]Tea instead of []*Tea with a million teas", into: Helps, why: "One object instead of a million, and hardly any pointers to follow."}
  - {text: "Making everything a pointer, to avoid copying", into: Hardly or not at all, why: "Usually makes it worse."}
  - {text: "Calling runtime.GC() now and then", into: Hardly or not at all, why: "Additional rounds that nobody needed."}
  - {text: "sync.Pool for buffers of 64 KB that every request needs", into: Helps, why: "Large, short-lived, frequent. That's what it's made for."}
:::

A pointer costs twice: when it's created, and at **every** round, when it's followed. A map with ten million entries without pointers in it is skipped, and one with strings as keys isn't, since a string is a pointer too.

:::quiz
questions:
  - q: "GOGC=100 and 200 MB alive. At around what size does the next round begin?"
    options: ["100 MB", "200 MB", "300 MB", "400 MB"]
    answer: 4
    why: 100 percent on top of what's alive.
  - q: "What does \"moved to heap\" mean?"
    options: ["An error", "The variable outlives its function, so it can't lie on the stack", "The variable's too large", "The garbage collector has moved it"]
    answer: 2
    why: For example because its address is returned. The compiler decides that when building.
  - q: "The container limit is 1 GB. What do you set?"
    options: ["GOMEMLIMIT to about 900 MiB", "GOGC=off", "GOMEMLIMIT to 2 GiB", "Nothing, Go recognises it"]
    answer: 1
    why: Leave some room for what the runtime doesn't count, such as memory from C libraries.
:::

:::video
youtube_id: ZMZpH4yT7M0
title: "Understanding Allocations: the Stack and the Heap - GopherCon SG 2019"
channel: Singapore Gophers
minutes: 22
why: "\"Sharing down stays on the stack, sharing up escapes to the heap.\" You'll keep that sentence."
:::

:::think
prompt: |
  A service holds 3 GB of living data in a map as a cache, and handles 2,000 requests per second. The CPU profile shows 25 percent in the garbage collector. GOGC is 100. What are your options, in the order in which you'd try them?
answer: |
  **1. GOGC to 200 or 300, with GOMEMLIMIT as the upper limit.** Fewer rounds, each of which has to go through 3 GB. That costs only memory, and is one line. **2. Create less** per request: the profile `allocs` shows who. Half as much rubbish means half as many rounds. **3. Fewer pointers** in the cache: values instead of `*T`, numbers or `[16]byte` as keys instead of strings. If neither the key nor the value contains pointers, the collector skips the contents. **4. Get the cache out**, into Redis or into a library that keeps it in a few large byte slices. That costs a trip over the network or an unpacking each time. The order goes from "one line" to "a rebuild", and usually you stop after the second.
:::
