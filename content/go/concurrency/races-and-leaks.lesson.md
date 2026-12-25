---
title: Finding races and leaks
level: advanced
minutes: 12
summary: The nastiest bugs in Go don't show up in tests. Three tools find them, the race detector, the goroutine profile and, new in 1.27, the leak profile.
outcomes:
  - Read a report from the race detector
  - Find goroutines that never end
  - Recognise the four usual causes in a review
key_points:
  - A data race isn't "a bit wrong". Anything can happen.
  - -race only finds what really runs. So run it in the tests and on one test server.
  - A rising number of goroutines is a leak, until the opposite is proved.
  - In 1.27 the runtime itself says which goroutines can never wake up again.
references:
  - {kind: docs, title: Data Race Detector, url: "https://go.dev/doc/articles/race_detector", source: The Go team, minutes: 7, why: "Usage, and a collection of typical races. The second part is worth more than the first."}
  - {kind: docs, title: Diagnostics, url: "https://go.dev/doc/diagnostics", source: The Go team, minutes: 11, why: "An overview of profiles, traces and debuggers, and when to use which."}
  - {kind: code, title: goleak, url: "https://github.com/uber-go/goleak", source: Uber, why: "Makes a test fail if a goroutine's left over at the end."}
interview:
  - q: What's the difference between a data race and a race condition?
    level: advanced
    a: A data race is when two goroutines access the same memory without synchronisation and at least one writes. The tool can find that. A race condition is when the result depends on the timing, even though each access is protected, for instance checking stock and taking it under two separate locks. No detector finds that, only thinking.
  - q: Memory and the number of goroutines are rising slowly. What do you do?
    level: advanced
    a: I fetch the goroutine profile twice, some time apart, and compare. The goroutines are grouped by stack, so a leak shows up as a group that grows. In 1.27 I look at the goroutineleak profile first. The stack shows where they're waiting, usually sending to a channel that nobody reads from, or an HTTP body that was never closed.
---
A dripping tap. You don't hear it during the day. The bill comes after three months.

Leaks and races are like that. Everything works, the tests are green, and on some Friday, everything's full.

## Races

```go
var hits int
http.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
	hits++          // each request runs in its own goroutine
})
```

You don't see that without looking for it. The detector does:

```text
$ go run -race .
WARNING: DATA RACE
Read at 0x00c000096088 by goroutine 100017:
  main.main.func2()
      main.go:8 +0x38

Previous write at 0x00c000096088 by goroutine 100016:
  main.main.func2()
      main.go:8 +0x48
```

Two lines are enough: **who's reading, who wrote before, both without a lock**. It never cries wolf. If it reports something, it's a bug.

But it only sees what **runs**. So have it on in all the tests (`go test -race ./...`), and let one instance in your test environment run with it. In production usually not, since it makes everything two to twenty times slower, and needs five to ten times the memory.

:::note
kind: warning
title: "\"It's only a bool\""
text: |
  "What could happen? In the worst case it reads the old value." No. The compiler may assume that nobody interferes. `for !done { }` can turn into an endless loop, because it reads `done` only once. With an interface or a slice, which consist of several words, somebody might even see half old and half new: a crash, or foreign memory. Use `atomic.Bool`.
:::

## Leaks

A goroutine that waits for ever costs a few kilobytes, plus **everything it's holding on to**: a request, a buffer of 5 MB, a connection.

:::slides
title: How a leak comes about
nodes:
  h: service 0,1.6 Handler
  c: queue 5,1.6 Channel | unbuffered
  a: worker 10,0 A
  b: worker 10,1.6 B
  d: worker 10,3.2 C
frames:
  - title: Three set off
    text: "The handler asks three services at the same time, and wants the first answer."
    links: ["h ~> a", "h ~> b", "h ~> d"]
  - title: A is the quickest
    text: "The handler takes A's answer, and it's gone."
    links: ["a ~> c", "c ~> h"]
    hot: [a]
  - title: Nobody's there any more
    text: "B and C want to send. There's nobody receiving. They wait. Still tomorrow, and the day after tomorrow too."
    links: ["b ..> c: waits for ever", "d ..> c: waits for ever"]
    hot: [b, d]
  - title: 100 requests per second
    text: "That's 200 stuck goroutines per second. 17 million a day, if it weren't already over after an hour."
    hot: [b, d]
:::

## Looking for them

Switch on the profiler in every service, on a port that can only be reached from the **inside**:

```go
import _ "net/http/pprof"
go http.ListenAndServe("localhost:6060", nil)
```

```bash
curl -s localhost:6060/debug/pprof/goroutine?debug=1 | head -20
```

It groups by stack. `4812 @ 0x43a1 ...` with your function underneath is all you need to know. The usual warning sign beforehand: a metric `go_goroutines` that rises along with uptime, like a staircase, and drops at every deployment.

**New in Go 1.27** is the profile `goroutineleak`. The garbage collector knows which channels are still reachable from anywhere. If nobody who's still running can reach the channel, the one waiting on it can **never** wake up. I tried it with the example above, ten goroutines, one received:

```text
goroutine 7 [chan send (leaked)]:
main.work.func1()
	main.go:4
created by main.work in goroutine 1
```

`(leaked)`: no more guessing whether it might come back after all. Its limits: if the channel's in a global variable, it counts as reachable, and it isn't reported.

## The four usual suspects

:::cards
title: What to look for in a review
items:
  - {front: "Sending without a way out", back: "ch <- result without select and ctx.Done(). Solution: that, or a buffer large enough for everyone."}
  - {front: "resp.Body not closed", back: "Two goroutines and a connection stay behind for each request. defer resp.Body.Close(), directly after checking the error."}
  - {front: "A ticker loop without an end", back: "for range ticker.C { } runs until the program ends. Add select with ctx.Done()."}
  - {front: "A subscription without unsubscribing", back: "The list of listeners grows, and holds everything they hold on to."}
:::

In tests, `goleak.VerifyNone(t)` from Uber or synctest helps: a synctest bubble only ends when all the goroutines in it have ended, and otherwise the test fails.

:::sort
prompt: What does it find?
buckets: [Race detector, Goroutine or leak profile, Only thinking]
items:
  - {text: "Two handlers write to the same map without a lock", into: Race detector, why: "A classic data race, provided that a test does it at the same time."}
  - {text: "Each request leaves a goroutine behind", into: Goroutine or leak profile, why: "A group in the profile that grows."}
  - {text: "Has() and Take() under separate locks", into: Only thinking, why: "Every access is protected, and still the result depends on the timing."}
  - {text: "Two people order the last tin, on two servers", into: Only thinking, why: "No memory's shared at all. That has to be solved in the database."}
:::

:::quiz
questions:
  - q: "go test -race is green. What do you know?"
    options: ["There are no races", "No race occurred in what the tests ran", "The program's fast", "There are no leaks"]
    answer: 2
    why: It only sees what's executed. If no test uses two goroutines at once, it can't find anything.
  - q: "Why does a leaked goroutine usually cost far more than 2 KB?"
    options: ["It holds on to everything that it still refers to", "It goes on calculating", "Its stack keeps growing", "The scheduler wakes it all the time"]
    answer: 1
    why: The request, buffers, connections. None of it can be cleared away.
  - q: "How does Go 1.27 recognise that a goroutine is leaked and not just waiting for a long time?"
    options: ["After an hour of waiting", "By its name", "It measures the CPU", "Nobody running can reach what it's waiting for"]
    answer: 4
    why: That's a proof and not a guess, and so there are no false alarms.
:::

:::read
title: Data Race Detector
url: https://go.dev/doc/articles/race_detector
source: The Go team
minutes: 7
why: "Read \"Typical Data Races\". You'll have written at least one of them yourself."
:::

:::think
prompt: |
  The number of goroutines on your service swings between 200 and 3,000 over the course of the day, and in the mornings it's at 200 again. Memory, on the other hand, rises by 1 percent a day. Is it a goroutine leak?
answer: |
  No. The number goes back every night, so they do end. It follows the load, and that's normal. Memory has another cause. Look at the **heap profile** (`/debug/pprof/heap`), two of them, a day apart: `go tool pprof -diff_base monday.pb.gz tuesday.pb.gz`. It shows what's been added. Typical in Go: a map that serves as a cache without a limit. A slice of 16 bytes that holds a large array. A `time.AfterFunc` that's never stopped. Note as well: a map doesn't give back memory for deleted entries by itself. If it once had ten million in it, its table stays large. Then it helps to build a new one from time to time.
:::
