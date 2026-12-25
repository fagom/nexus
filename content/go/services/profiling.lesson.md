---
title: Making it faster, with proof
level: advanced
minutes: 12
summary: Go comes with a profiler, benchmarks and a tracer. You measure, change one thing, measure again, and discover that it was something quite different.
outcomes:
  - Write a benchmark and read its three numbers
  - Collect and interpret CPU and heap profiles
  - Know when to stop
key_points:
  - Measure first. Your guess is usually wrong.
  - Allocations are often the cause, in the CPU profile too.
  - pprof works on the running service, in production as well.
  - Compare with benchstat, and don't trust a single run.
references:
  - {kind: article, title: Profiling Go Programs, url: "https://go.dev/blog/pprof", source: The Go blog, minutes: 18, why: "Makes a program many times faster, step by step. The method hasn't aged."}
  - {kind: docs, title: Diagnostics, url: "https://go.dev/doc/diagnostics", source: The Go team, minutes: 11, why: "Which tool for which question."}
  - {kind: docs, title: Profile-guided optimization, url: "https://go.dev/doc/pgo", source: The Go team, minutes: 12, why: "A few percent for free, using a profile from production."}
  - {kind: video, title: "GopherCon 2019: Two Go Programs, Three Different Profiling Techniques", url: "https://www.youtube.com/watch?v=nok0aYiGiYA", source: Dave Cheney, minutes: 43, why: "CPU, memory and trace, live on two small programs."}
interview:
  - q: How do you go about it when a Go service needs too much CPU?
    level: intermediate
    a: I fetch a CPU profile for 30 seconds from the running service under real load, and look at the flame graph. If a lot goes on mallocgc and the garbage collector, I look at the heap profile with alloc_space to see who's creating so much. Then I write a benchmark for this place, change it, compare with benchstat, and check in production whether it's helped.
  - q: What's the difference between alloc_space and inuse_space?
    level: advanced
    a: inuse_space is what's alive right now, and I look at that for high memory or leaks. alloc_space is everything that has ever been created, most of it long gone. I look at that when the garbage collector has too much to do and takes up CPU.
---
Your electricity bill is too high. You suspect the television. Then you put a meter on every socket for a day, and it's the old freezer in the cellar.

A profiler is that meter. And the freezer is nearly always a surprise.

## Benchmarks

```go
func BenchmarkFilter(b *testing.B) {
	b.ReportAllocs()
	for b.Loop() {
		Filter(lines)
	}
}
```

```text
$ go test -bench Filter
BenchmarkFilter-8    236    1524710 ns/op    4051060 B/op    48007 allocs/op
```

One call: 1.5 ms, 4 MB, **48,007 allocations** for 1,000 lines. 48 for each line! That's the clue. The code:

```go
for _, line := range lines {
	if ok, _ := regexp.MatchString(`^[a-z]+-\d+$`, line); ok { ... }
}
```

`regexp.MatchString` translates the expression **each time**. Once outside, `var re = regexp.MustCompile(...)`, and in the loop only `re.MatchString(line)`:

:::bars
title: One line moved
unit: " µs"
caption: "1,000 lines. Twelve times faster, and 1,000 instead of 48,007 allocations. No clever algorithm, just not doing the same thing a thousand times."
items:
  - {label: Translated in the loop, value: 1525}
  - {label: Translated once, value: 121}
:::

`b.Loop()` (since 1.24) makes sure that the compiler doesn't optimise away the thing you're measuring, and only times the loop. In older code it says `for i := 0; i < b.N; i++`.

One run proves nothing, since your browser's running as well. Therefore:

```bash
go test -bench Filter -count 10 > old.txt
# change something
go test -bench Filter -count 10 > new.txt
benchstat old.txt new.txt
```

`benchstat` says whether the difference is genuine, or `~` if it's noise.

## Profiles of the running service

With `net/http/pprof` on an internal port (you know that from the lesson on leaks):

```bash
go tool pprof -http=: 'http://localhost:6060/debug/pprof/profile?seconds=30'
go tool pprof -http=: http://localhost:6060/debug/pprof/heap
```

The browser opens, since 1.26 with a **flame graph** straight away. Wide means a lot.

:::cards
title: Which profile for which question?
items:
  - {front: "profile (CPU)", back: "Where's it computing? 100 looks per second. It costs so little that you can do it in production."}
  - {front: "heap, inuse_space", back: "What's in memory right now? With high use, or for leaks."}
  - {front: "allocs, alloc_space", back: "Who creates the most? If the garbage collector has too much to do."}
  - {front: "goroutine", back: "Who's hanging about where?"}
  - {front: "block and mutex", back: "Who's waiting for whom? Have to be switched on (runtime.SetMutexProfileFraction)."}
  - {front: "trace", back: "Exactly what happened, microsecond by microsecond. For \"the CPU's idle, and it's slow all the same\"."}
:::

## Reading: flat and cum

`go tool pprof` also shows a table with two columns. **flat** is the time in the function itself. **cum** also includes everything that it called.

:::slides
title: What does the profile say?
frames:
  - title: Large cum, no flat
    text: "handleOrder is involved in 90 percent, but does nothing itself. It just passes on. Look further down."
    viz:
      - type: table
        cols: [function, flat, cum]
        cells: [["handleOrder", "0%", "90%"]]
        tones: {"0,2": amber}
  - title: Here it goes on
    text: "json.Marshal: 35 percent with everything it calls."
    viz:
      - type: table
        cols: [function, flat, cum]
        cells: [["handleOrder", "0%", "90%"], ["json.Marshal", "4%", "35%"]]
        tones: {"1,2": amber}
  - title: The surprise
    text: "mallocgc has 28 percent. That's memory being handed out. Not a place in your code, but a **symptom**: something's creating too much."
    viz:
      - type: table
        cols: [function, flat, cum]
        cells: [["handleOrder", "0%", "90%"], ["json.Marshal", "4%", "35%"], ["runtime.mallocgc", "11%", "28%"]]
        tones: {"2,2": bad}
  - title: Ask the other profile
    text: "The profile allocs shows who: buildLines puts texts together with +=. That's what you repair, and mallocgc becomes smaller by itself."
    viz:
      - type: table
        title: allocs
        cols: [function, share]
        cells: [["buildLines", "71%"], ["json.Marshal", "9%"]]
        tones: {"0,1": found}
:::

## The usual repairs

1. **Take it out of the loop.** Regular expressions, templates, clients, time zones.
2. **Say the size beforehand.** `make([]T, 0, n)`, `strings.Builder` with `Grow`.
3. **Don't convert back and forth** between `[]byte` and `string`.
4. **Bundle** database queries. That's often a hundred times more than all the others together.
5. **`-pgo`**: put a CPU profile from production next to `main.go` as `default.pgo`. The compiler uses it to optimise the hot places. A few percent for nothing.

:::note
kind: insight
title: When do you stop?
text: |
  If a request takes 80 ms, 75 of which are the database, then making the Go part twice as fast brings 2.5 ms. Nobody notices. Before you begin, set a goal ("below 200 ms for 99 percent", "half as many servers"). Once it's reached, stop. Fast code that nobody can read any more is expensive too.
:::

:::sort
prompt: Where do you look?
buckets: [CPU profile, Heap profile, trace or block profile]
items:
  - {text: "All cores are full", into: CPU profile, why: "What's being computed?"}
  - {text: "RAM rises until OOM", into: Heap profile, why: "inuse_space, two of them compared."}
  - {text: "16 cores, but it only uses 2, and is slow", into: trace or block profile, why: "Someone's waiting for somebody, for example a lock."}
  - {text: "20 percent of the time goes on the garbage collector", into: Heap profile, why: "alloc_space shows who's creating so much."}
:::

:::quiz
questions:
  - q: "What do 48,007 allocs/op for 1,000 lines tell you?"
    options: ["Nothing", "Something's being built anew for each line", "Memory's leaking", "The computer's too small"]
    answer: 2
    why: 48 per line. In a loop, that's nearly always something that belongs outside.
  - q: "handler has flat 0 % and cum 92 %. What do you do?"
    options: ["Rewrite handler", "Give it more goroutines", "Look at what it calls", "Ignore the profile"]
    answer: 3
    why: The time's in the functions below it.
  - q: "A benchmark is 3 percent faster after your change. Is that real?"
    options: ["Only benchstat with several runs can say", "Yes", "No, never", "Only with -race"]
    answer: 1
    why: A few percent often lie within the noise.
:::

:::video
youtube_id: nok0aYiGiYA
title: GopherCon 2019 - Two Go Programs, Three Different Profiling Techniques - Dave Cheney
channel: Gopher Academy
minutes: 43
why: "A word counter becomes as fast as wc. You see every wrong turn as well."
:::

:::think
prompt: |
  You've halved the CPU time of a function in the benchmark. In production nothing changes at all. Name three possible explanations.
answer: |
  First: the function was **never the bottleneck**. It was 2 percent of the time, and halved that's 1 percent. The profile would've said so beforehand. Second: your benchmark uses **different data**. 10 lines instead of 10,000, always the same input (caches and branch prediction love that), or a string that exists in the real world only with umlauts. Third: production's limited by **waiting**, for the database, a lock, a full pool. Then less CPU helps the bill, but not the response time. And a fourth, which is embarrassing and happens: the new version wasn't deployed at all. `go version -m ./binary` shows the commit it was built from.
:::
