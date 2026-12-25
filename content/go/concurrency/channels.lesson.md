---
title: Channels
level: intermediate
minutes: 13
summary: A channel hands something from one goroutine to another, and makes both meet at the same time. The rules are few, but every one of them is an interview question.
outcomes:
  - Explain unbuffered and buffered channels
  - Know what happens with nil, closed and full channels
  - Decide who closes
key_points:
  - Unbuffered means handing over in person. Both have to be there.
  - A buffer smooths out peaks. It doesn't solve a permanent overload.
  - Only the sender closes, and only once everyone's finished sending.
  - Reading from a closed one gives zero values at once. Writing to it panics.
references:
  - {kind: video, title: "GopherCon 2017: Understanding Channels", url: "https://www.youtube.com/watch?v=KBZlN0izeiY", source: Kavya Joshi, minutes: 22, why: "Looks inside a channel, and it's wonderfully simple."}
  - {kind: video, title: "Google I/O 2012: Go Concurrency Patterns", url: "https://www.youtube.com/watch?v=f6kdp27TYZs", source: Rob Pike, minutes: 51, why: "The classic. From a boring talker to a parallel search."}
  - {kind: article, title: "Go Concurrency Patterns: Pipelines and cancellation", url: "https://go.dev/blog/pipelines", source: The Go blog, minutes: 15, why: "Channels in a row, and what happens if someone at the end leaves early."}
interview:
  - q: What happens when you read from or write to a nil channel or a closed one?
    level: intermediate
    a: With a nil channel both block for ever, and closing it panics. With a closed one, reading returns what's still in the buffer and after that the zero value with ok equal to false, at once. Writing to it panics, and so does closing it a second time.
  - q: When do you take a mutex instead of a channel?
    level: intermediate
    a: A mutex when it's about protecting a state, a counter or a cache. A channel when it's about handing something over, distributing work or signalling an event. A mutex is also faster. If you're building a goroutine that does nothing but guard a map, a mutex would have been simpler.
---
You're handing a hot pan to someone. You don't let go until they've got hold of it. Both have to be there, and at that moment they both know it's happened.

That's an **unbuffered** channel. A **buffered** one is the serving hatch: you put the plate down and go, as long as there's room.

## Handing over

```go
ch := make(chan Order)       // unbuffered

go func() { ch <- order }()  // send: waits until somebody takes it
o := <-ch                    // receive: waits until something comes
```

:::slides
title: With and without a buffer
nodes:
  s: worker 0,1.4 Sender
  c: queue 5,1.4 Channel
  r: worker 10,1.4 Receiver
frames:
  - title: Unbuffered, nobody there
    text: "The sender has something, but the receiver's still busy. The sender **waits**. A brake, for free."
    links: ["s ..> c: waits"]
    hot: [s]
  - title: The receiver comes
    text: "Both are there: handed over, and both carry on. Afterwards the sender **knows** that it's been taken."
    links: ["s ~> c", "c ~> r"]
  - title: "With make(chan Order, 3)"
    text: "Three fit in. The sender puts them down and goes on. It only waits for the fourth. But it no longer knows whether anyone's taken them."
    links: ["s ~> c: 3 inside"]
    hot: [c]
  - title: Permanently too slow
    text: "If the receiver's always slower than the sender, any buffer fills up at some point. A larger one only puts it off, and hides it."
    links: ["s ..> c: full", "c -> r"]
    hot: [c]
:::

Handing over costs something. I measured about 140 ns unbuffered, since two goroutines have to be woken, and 40 ns with a buffer of 128. For a million small things it's worth handing them over in bundles.

Which size? **0 or 1** in most cases, or a number for which you have a reason ("as many as there are workers"). `make(chan T, 1000)` without a reason is usually an attempt to hide a problem.

## Closing means: there's nothing more

```go
go func() {
	defer close(ch)
	for _, o := range orders {
		ch <- o
	}
}()

for o := range ch {      // ends by itself when ch is closed and empty
	process(o)
}
```

`close` isn't like closing a file. It isn't for tidying up, but a **message to the receivers**: "Nothing more's coming." If nobody's waiting for that, you don't need to close at all. The garbage collector clears it away.

:::cards
title: The table that everybody asks about
items:
  - {front: "Reading from an empty one", back: "Waits."}
  - {front: "Writing to a full one", back: "Waits."}
  - {front: "Reading from a closed one", back: "First what's left, then immediately the zero value. v, ok := <-ch gives ok = false."}
  - {front: "Writing to a closed one", back: "**panic**"}
  - {front: "Closing a closed one", back: "**panic**"}
  - {front: "Reading from or writing to a nil channel", back: "Waits **for ever**. Sounds useless, but in a select it's a neat way of switching off a branch."}
:::

Since writing to a closed one panics, the most important rule follows: **only the sender closes, never the receiver.** With several senders none of them may close, because they don't know whether the others have finished. Then somebody waits for all of them:

```go
go func() {
	wg.Wait()     // all the senders are finished
	close(out)
}()
```

## A closed channel as a signal for all

Something sent goes to **one** receiver. Closing reaches **all** of them. That's how you call to a hundred goroutines at once:

```go
stop := make(chan struct{})
// a hundred goroutines wait: <-stop
close(stop)         // all of them wake up
```

`struct{}` needs no memory. It's only about the signal. That's exactly how `ctx.Done()` works, coming in the next lesson.

In the signature you say who may do what, and the compiler checks it:

```go
func produce(out chan<- Order)    // may only send
func consume(in <-chan Order)     // may only receive, and not close
```

## Everyone's asleep

```text
fatal error: all goroutines are asleep - deadlock!

goroutine 1 [chan send]:
main.main()
	main.go:15
```

`ch <- 1` in main, without anyone receiving. Go notices this if **all** are stuck. In a web server there's always somebody awake, and so you hear nothing. There the goroutine simply hangs, and that's called a leak.

:::sort
prompt: Channel or mutex?
buckets: [Channel, Mutex or atomic]
items:
  - {text: "Spread jobs over ten workers", into: Channel, why: "Handing over."}
  - {text: "A counter for requests", into: Mutex or atomic, why: "A state. atomic.Int64 is enough."}
  - {text: "Tell everyone: we're stopping", into: Channel, why: "Closing reaches everybody."}
  - {text: "A map as a cache, read by all", into: Mutex or atomic, why: "Protect it with a RWMutex, done."}
  - {text: "Return the result of a calculation later", into: Channel, why: "A channel with a buffer of 1."}
:::

There's a well-known Go proverb: don't communicate by sharing memory, share memory by communicating. It's good advice for structure, and not a prohibition of mutexes. The standard library is full of them.

:::quiz
questions:
  - q: "What does <-ch return if ch is closed and empty?"
    options: ["It waits for ever", "It panics", "An error", "The zero value, at once"]
    answer: 4
    why: With v, ok := <-ch you recognise it by ok being false.
  - q: "Three goroutines send to the same channel. Who closes it?"
    options: ["The first to finish", "Somebody who waits for all three", "The receiver", "Each of them, to be safe"]
    answer: 2
    why: Otherwise one of them writes to a closed channel, and the program panics.
  - q: "A queue keeps running full because the receiver's too slow. What does a buffer ten times as large do?"
    options: ["It postpones the problem", "It solves it", "It speeds up the receiver", "It loses data"]
    answer: 1
    why: And it makes the waiting longer. You need faster or more receivers, or have to accept less.
:::

:::video
youtube_id: KBZlN0izeiY
title: GopherCon 2017 - Understanding Channels - Kavya Joshi
channel: Gopher Academy
minutes: 22
why: "A ring, a lock and two queues. After that, there's no mystery left."
:::

:::think
prompt: |
  ```go
  func first(ctx context.Context, urls []string) string {
      ch := make(chan string)
      for _, u := range urls {
          go func() { ch <- fetch(ctx, u) }()
      }
      return <-ch
  }
  ```
  Returns the fastest answer. It works. After a week in production, memory's full. Why, and what's the smallest correction?
answer: |
  Only **one** receives. With five URLs, four goroutines stay stuck at `ch <- ...` for ever, since nobody will ever take it from them. With each call, four more are added, together with their answers. The smallest correction: `make(chan string, len(urls))`. Then there's room for each of them, all can put down their result and end, and the garbage collector clears the channel away. Better still: also cancel the slower ones, `ctx, cancel := context.WithCancel(ctx); defer cancel()`, so that they don't go on working for nothing. In Go 1.27 such leaks show up in the profile `/debug/pprof/goroutineleak`, and this function would've been found there straight away.
:::
