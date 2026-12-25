---
title: Patterns that prove themselves
level: advanced
minutes: 13
summary: Limited workers, stop at the first error, a pipeline. Three building blocks cover most of what you'll need, and all three have a proper ending.
outcomes:
  - Limit how many things happen at once
  - Use errgroup for work that belongs together
  - Build a pipeline that also stops cleanly halfway
key_points:
  - Always limit. The limit is set by what's behind it, not by Go.
  - errgroup starts, limits, waits and cancels at the first error.
  - In a pipeline every stage closes its own output.
  - Every send needs a way out through ctx.Done().
references:
  - {kind: docs, title: errgroup, url: "https://pkg.go.dev/golang.org/x/sync/errgroup", source: The Go team, minutes: 7, why: "Tiny, and used in nearly every service."}
  - {kind: article, title: "Go Concurrency Patterns: Pipelines and cancellation", url: "https://go.dev/blog/pipelines", source: The Go blog, minutes: 15, why: "The complete derivation, with checksums for a folder."}
  - {kind: video, title: Master Go Programming With These Concurrency Patterns, url: "https://www.youtube.com/watch?v=qyM8Pi1KiiM", source: Kantan Coding, minutes: 46, why: "Generator, fan-out, fan-in and pipeline, written live."}
  - {kind: video, title: "#18 Golang - Building an Efficient Worker Pool", url: "https://www.youtube.com/watch?v=ZWMiKQXmh9s", source: codeHeim, minutes: 9, why: "The worker pool on its own, briefly."}
interview:
  - q: Write a worker pool.
    level: intermediate
    a: One input channel, a fixed number of goroutines that read from it with range, a WaitGroup, and an output channel. The sender closes the input when there's nothing left. A separate goroutine waits for the group and then closes the output. On every send I add a select with ctx.Done, so that nobody hangs if it's stopped early.
  - q: What does errgroup do that a WaitGroup doesn't?
    level: intermediate
    a: It collects the first error, cancels a shared context so that the others can stop, and can limit how many run at once with SetLimit. A WaitGroup only counts. If all the results are wanted despite individual errors, a WaitGroup with an error per place is the better choice.
---
Thousands of letters have to go into envelopes. You could call a thousand people into the room. They'd stand on each other's feet, and there are only four tables.

So: four tables, four people, one pile. Whoever has finished takes the next one.

## How many at once?

I processed 200 jobs, each of which mostly waits for a millisecond:

:::bars
title: 200 jobs, different numbers of workers
unit: " ms"
caption: "With pure waiting, more workers help almost without limit. In reality something's waiting behind them, a database with 20 connections or an API with a limit, and that sets the number."
items:
  - {label: 1 worker, value: 235}
  - {label: 4 workers, value: 62}
  - {label: 16 workers, value: 15}
  - {label: 64 workers, value: 5}
:::

For **computing**, as many as cores. For **waiting**, as many as the other side can take. Never "one per element, and we'll see".

## errgroup, for nearly everything

```go
g, ctx := errgroup.WithContext(ctx)
g.SetLimit(10)

for i, id := range ids {
	g.Go(func() error {
		p, err := fetchPrice(ctx, id)
		if err != nil {
			return fmt.Errorf("price %s: %w", id, err)
		}
		prices[i] = p
		return nil
	})
}
if err := g.Wait(); err != nil {
	return nil, err
}
```

:::slides
title: What happens on an error
nodes:
  g: service 0,1.6 errgroup | limit 3
  a: worker 5.4,0 Price 1
  b: worker 5.4,1.6 Price 2
  c: worker 5.4,3.2 Price 3
  d: doc 10.8,1.6 Prices 4 to 200
frames:
  - title: Three at a time
    text: "g.Go waits when three are already running. So the loop brakes itself."
    links: ["g ~> a", "g ~> b", "g ~> c"]
  - title: One fails
    text: "Price 2 returns an error. errgroup remembers it (only the first) and cancels ctx."
    links: ["b ~> g: error"]
    hot: [b]
  - title: The others stop
    text: "Prices 1 and 3 have been given the same ctx, and so their HTTP requests break off. The rest start with a cancelled context, and end immediately."
    links: ["g ..> a: cancelled", "g ..> c: cancelled", "g ..> d: cancelled"]
    hot: [d]
  - title: Wait
    text: "Only returns once **all** have finished. No goroutine remains behind."
    links: ["a -> g", "c -> g"]
    hot: [g]
:::

This is the right pattern if everything's worthless when one part's missing. If you'd rather have "as much as possible" (three of four widgets on a page), don't return the error, but store it with its result.

## Worker pool with channels

If the jobs come in continually rather than being in a list:

```go
func process(ctx context.Context, in <-chan Job, workers int) <-chan Result {
	out := make(chan Result)
	var wg sync.WaitGroup
	for range workers {
		wg.Go(func() {
			for job := range in {              // ends when in is closed
				select {
				case out <- do(ctx, job):
				case <-ctx.Done():         // nobody's listening any more
					return
				}
			}
		})
	}
	go func() {
		wg.Wait()
		close(out)                         // only when all have finished
	}()
	return out
}
```

Three things in it are important, and all three are often forgotten:

1. **`select` when sending.** Without `ctx.Done()`, all the workers hang if the receiver leaves early.
2. **`close(out)` after `wg.Wait()`**, in a goroutine of its own. Otherwise nobody's listening while you're waiting.
3. **The function returns the channel**, and looks after closing it. Whoever creates it closes it.

## Pipeline

Several such stages one after another: read, shrink, upload.

:::diagram
title: Three stages, each with its own number
nodes:
  a: doc 0,1.4 Read | 1
  b: worker 4.6,1.4 Shrink | 8, one per core
  c: worker 9.2,1.4 Upload | 30, it waits
  d: blob 13.8,1.4 Storage
links:
  - "a ~> b"
  - "b ~> c"
  - "c ~> d"
caption: Unbuffered channels in between brake automatically. If uploading stalls, reading soon does too, and memory stays small.
:::

Each stage gets the number that suits **its** kind of work. That's better than 30 workers that each do everything, since then 30 would also be computing at once on 8 cores.

:::note
kind: insight
title: Often you don't need any of it
text: |
  A web server already handles each request in its own goroutine. Within a request, usually one after the other is fine. Concurrency makes code more difficult. Begin without it, measure, and then add it in the place where the time's really being spent.
:::

:::sort
prompt: Which pattern?
buckets: [errgroup, WaitGroup and errors per place, Worker pool]
items:
  - {text: "User, orders and settings for one page. Without the user, it's no use.", into: errgroup, why: "All or nothing, and stop early."}
  - {text: "Check 500 links, and list all the broken ones at the end", into: WaitGroup and errors per place, why: "An error is a result here, and not a reason to stop."}
  - {text: "Messages come from a queue, day and night", into: Worker pool, why: "No end in sight. A fixed number that keeps on taking."}
:::

:::quiz
questions:
  - q: "What sets the number of workers when each one queries a database?"
    options: ["The number of cores", "The number of jobs", "How many connections the database can take", "GOMAXPROCS"]
    answer: 3
    why: The workers are mostly waiting. The limit's on the other side.
  - q: "Why does close(out) run in a goroutine of its own after wg.Wait()?"
    options: ["So that the function can return the channel while the workers are still running", "It's faster", "wg.Wait isn't allowed in main", "So that several can close"]
    answer: 1
    why: If the function itself were to wait, nobody would read from out, and the workers would hang while sending.
  - q: "With errgroup.WithContext one task fails. What happens to the others?"
    options: ["They're ended by force", "They run on unaffected", "They're started again", "Their context is cancelled, and Wait waits until they've ended"]
    answer: 4
    why: So they have to use the context, or they run to their end.
:::

:::video
youtube_id: 8Rn8yOQH62k
title: "#21 Golang - Concurrency: Pipeline Pattern"
channel: codeHeim
minutes: 13
why: "Builds a pipeline from single stages. Write along, and add cancelling through the context yourself."
:::

:::think
prompt: |
  An import with 10 workers uses errgroup. One in ten thousand lines is faulty. The whole import breaks off each time, after half an hour. How would you change it?
answer: |
  One faulty line isn't a reason to throw away 9,999 good ones. So **distinguish** the errors. Faulty data: note the line and the reason, go on, and show a list at the end. No connection to the database: stop, since nothing would work after that. In code: the function returns `nil` for data errors, after writing them into a list with a mutex, and only returns the serious ones to the group. On top of that, a safety net: if more than, say, 5 percent are faulty, stop anyway, because then it's probably the wrong file. And note how far you've got, so that a restart after half an hour doesn't begin from the start.
:::
