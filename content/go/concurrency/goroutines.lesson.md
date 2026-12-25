---
title: Goroutines
level: intermediate
minutes: 12
summary: The word go in front of a call, and it runs alongside. A hundred thousand of them are no problem. The difficulty lies in knowing when they're finished.
outcomes:
  - Start goroutines and wait for them
  - Explain how thousands of them run on a few threads
  - Say for each goroutine how it ends
key_points:
  - A goroutine costs around 2 to 3 KB. A thread costs a great deal more.
  - When main ends, all the others end too, wherever they are.
  - WaitGroup.Go starts and counts. Wait waits.
  - Never start one without knowing how it ends.
references:
  - {kind: video, title: Concurrency is not Parallelism, url: "https://www.youtube.com/watch?v=oV9rvDllKEg", source: Rob Pike, minutes: 31, why: "The most famous Go talk, with gophers carting books about."}
  - {kind: video, title: "GopherCon 2018: The Scheduler Saga", url: "https://www.youtube.com/watch?v=YHRO5WQGh0k", source: Kavya Joshi, minutes: 31, why: "Invents the scheduler step by step. Afterwards you understand why it's the way it is."}
  - {kind: docs, title: Container-aware GOMAXPROCS, url: "https://go.dev/blog/container-aware-gomaxprocs", source: The Go blog, minutes: 8, why: "Why Go programs in containers have been running better since 1.25."}
interview:
  - q: What's the difference between a goroutine and an OS thread?
    level: intermediate
    a: The Go runtime manages goroutines, and the kernel manages threads. A goroutine begins with a stack of a few kilobytes that grows as needed, and switching between them stays inside the program. The runtime spreads many goroutines over a few threads. If one waits for the network, it gives up its thread, and another one runs on it.
  - q: What's the difference between concurrency and parallelism?
    level: beginner
    a: Concurrency is about structure, dealing with several things that overlap in time. Parallelism is about running them really at the same moment, on several cores. A concurrent program also works on a single core, just not in parallel.
---
You put the kettle on. While the water's heating, you grind the coffee and put cups out. One person, three things, no hurry.

That's **concurrency**: several things are on the go. If a second person helps you, it's also **parallel**. You need the first for structure, and the second for speed.

## One word

```go
go sendEmail(order)      // runs alongside
fmt.Println("done")      // doesn't wait for it
```

That's everything you need to start one. And the first trap is already in it: if `main` ends, **everything** ends. The email may never have been sent.

So you have to wait:

```go
var wg sync.WaitGroup
for _, url := range urls {
	wg.Go(func() {
		fetch(url)
	})
}
wg.Wait()       // until all of them have finished
```

`wg.Go` (since 1.25) counts up, starts, and counts down at the end. In older code you'll see `wg.Add(1)`, `go func() { defer wg.Done(); ... }()`. It's the same thing with more places for mistakes.

:::note
kind: definition
title: The old loop variable trap
text: |
  Until Go 1.21, all the passes of a loop shared **one** variable, so all the goroutines often fetched the last URL. Since 1.22 each pass has its own. Lines such as `url := url` in older code were the way round it, and can go.
:::

## Why so many are possible

I started 100,000 goroutines, all at once: a third of a second, and 2.8 KB each. So 280 MB for a hundred thousand. Starting one takes under 0.2 µs. With real threads the computer would've given up long before.

:::slides
title: Many goroutines, few threads
nodes:
  q: queue 0,1.6 Ready | 5,000
  a: worker 5,0 Thread 1
  b: worker 5,3.2 Thread 2
  n: search 10.4,1.6 Waiting | for the network
frames:
  - title: Sharing out
    text: "The Go scheduler puts ready goroutines onto threads, about one per core. (GOMAXPROCS says how many run at once.)"
    links: ["q ~> a", "q ~> b"]
  - title: One is waiting
    text: "The goroutine on thread 1 reads from the network. Nothing there yet. It's parked, and the thread's **free** at once."
    links: ["a ~> n: parked"]
    hot: [n]
  - title: The next one, please
    text: "Thread 1 takes another. Nobody stands about. That's why you can write simple, waiting code in Go, and it still scales."
    links: ["q ~> a"]
    hot: [a]
  - title: Data has arrived
    text: "The kernel reports it (epoll, you'll remember), and the parked one goes back into the queue. It never noticed."
    links: ["n ~> q: ready"]
    hot: [q]
:::

Queues also exist for each thread separately, and whoever's idle **steals** half of someone else's. And if a goroutine computes for too long, it's interrupted after about 10 ms, so that nobody starves.

This is the great difference to `async` and `await`: there are no two kinds of functions. Everything can wait, and nobody has to say so in the signature.

## Collecting results

Each writes into **its own** place. Then they don't get in each other's way, and you need no lock:

```go
prices := make([]int, len(ids))
errs := make([]error, len(ids))
for i, id := range ids {
	wg.Go(func() {
		prices[i], errs[i] = lookup(ctx, id)
	})
}
wg.Wait()
if err := errors.Join(errs...); err != nil { ... }
```

`append` instead of `prices[i]` would be a bug. All of them would change the same slice, and results would get lost.

## The question to ask every time

**How does this goroutine end?**

:::sort
prompt: Does it end?
buckets: ["Yes", "No, a leak"]
items:
  - {text: "Works through a slice, then returns", into: "Yes", why: "Finite."}
  - {text: "Waits on a channel that nobody will ever write to again", into: "No, a leak", why: "It hangs for ever, with everything it holds."}
  - {text: "for { doSomething(); time.Sleep(time.Minute) }", into: "No, a leak", why: "Nobody can stop it. It needs a context."}
  - {text: "Reads from a channel until it's closed, and the sender closes it", into: "Yes", why: "Clear agreement."}
:::

Three rules that prevent most of the trouble:

- **The caller decides** whether something runs alongside. Offer `Fetch()`, and not a function that secretly starts goroutines. Whoever wants to can write `go`.
- **Whoever starts one waits for it.** Not "somewhere, some time".
- **Not without limit.** A goroutine for each of a million lines costs you nothing in Go, but the database behind it does mind.

And one more: a `panic` in any goroutine ends the **whole** program. A `recover` in main doesn't help. In a web server, only the handler's own goroutine is protected.

:::quiz
questions:
  - q: "What happens to running goroutines when main returns?"
    options: ["They're finished first", "They end immediately", "They become processes of their own", "main waits for 10 seconds"]
    answer: 2
    why: Whoever wants their results has to wait, for instance with a WaitGroup.
  - q: "Why is a goroutine that's waiting for the network so cheap?"
    options: ["Go doesn't use the network", "It's running in the kernel", "It gives up its thread and only costs a little memory", "It's restarted later"]
    answer: 3
    why: The thread takes the next one straight away.
  - q: "Ten goroutines append to the same slice. What happens?"
    options: ["Results get lost, it's a data race", "It works, append is safe", "The compiler refuses", "It gets slow, but is right"]
    answer: 1
    why: Give each its own index, or put a lock around it.
:::

:::video
youtube_id: oV9rvDllKEg
title: Concurrency is not Parallelism by Rob Pike
channel: gnbitcom
minutes: 31
why: "Rob Pike shows how one structures a task before thinking about cores."
:::

:::think
prompt: |
  An HTTP handler answers and starts `go saveStatistics(r)` just before that. In tests everything's fine. In production, some statistics are missing, and sometimes there are strange values in them. Find three problems.
answer: |
  First: **the request belongs to the handler.** After it returns, `net/http` may close and reuse the body and the like. Copy what you need beforehand. Second: if the function uses `r.Context()`, that's **cancelled** as soon as the handler finishes, and so the database call breaks off. `context.WithoutCancel(r.Context())` keeps the values without the cancelling, and then set a timeout of your own. Third: during a **deployment** the server shuts down, waits for open requests, and knows nothing of this goroutine. So those statistics are lost. Better: a queue in the server with a fixed number of workers, which are waited for at shutdown. If they really mustn't be lost, they belong in a proper queue or in the same transaction.
:::
