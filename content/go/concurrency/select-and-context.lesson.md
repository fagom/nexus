---
title: Waiting for several things, and stopping
level: intermediate
minutes: 13
summary: select waits for whatever comes first. context carries the message "you can stop now" through all the layers, and saves you work that nobody needs any more.
outcomes:
  - Combine several channels with select
  - Pass on timeouts and cancellation through the whole program
  - Avoid the usual mistakes with context
key_points:
  - select takes whichever is ready. If there are several, it draws lots.
  - Context always comes first, and is passed on rather than stored.
  - Every WithTimeout needs a defer cancel().
  - Cancelling is a request. Your code has to look at it.
references:
  - {kind: article, title: "Go Concurrency Patterns: Context", url: "https://go.dev/blog/context", source: The Go blog, minutes: 10, why: "The original idea, with a small search server."}
  - {kind: video, title: This is the BEST Golang Context Package Tutorial, url: "https://www.youtube.com/watch?v=uiUCIz-3CWM", source: Melkey, minutes: 12, why: "Timeout, cancelling and values, one after the other."}
  - {kind: video, title: "Golang Context Package: It's More Than You Think!", url: "https://www.youtube.com/watch?v=BkzgYfygDy8", source: Alex Mux, minutes: 8, why: "Short, with good pictures of the tree of contexts."}
interview:
  - q: What's context.Context for?
    level: intermediate
    a: Mainly for cancelling and deadlines across several functions and services. If a user breaks off, the database query should stop too. In addition it carries a few values that belong to the request, such as a trace ID. It's the first parameter by convention, and you don't store it in a struct.
  - q: What happens if you forget cancel?
    level: intermediate
    a: The context stays registered with its parent, with its timer, until the time's up or the parent ends. With WithCancel on a long-lived parent, that's a leak. That's why you write defer cancel() directly below. go vet warns about it too. Calling it twice does no harm.
---
You've ordered a pizza and tell yourself: "If it isn't here by eight, I'll cook." You're waiting for **two things**: the doorbell and the clock. Whichever comes first decides.

And if you cook, you should **cancel** the pizza. Otherwise somebody goes on baking for nobody.

`select` is the first part, and `context` the second.

## select

```go
select {
case order := <-orders:
	process(order)
case <-time.After(5 * time.Second):
	return errors.New("no order within 5 seconds")
case <-ctx.Done():
	return ctx.Err()
}
```

It waits until **one** case can go ahead. If several can, it **draws lots**, and doesn't take the uppermost. That's on purpose, so that nobody starves.

With `default` it doesn't wait at all:

```go
select {
case queue <- job:
default:
	return ErrBusy      // full. Better to say so than to wait
}
```

This is a very useful pattern: a server that refuses quickly when overloaded stays alive.

## The tree of contexts

:::slides
title: A user closes the tab
nodes:
  r: client 0,1.6 Request | 10 s
  h: service 4.4,1.6 Handler
  d: db 9,0 Database | 2 s
  p: server 9,1.6 Price service | 1 s
  s: search 9,3.2 Search
frames:
  - title: Handed down
    text: "The request has a context. For the database, the handler makes a **child** of it with 2 seconds, and for the prices one with 1 second."
    links: ["r -> h", "h -> d: ctx", "h -> p: ctx", "h -> s: ctx"]
  - title: One runs out of time
    text: "The price service needs too long. Only its context expires. The others carry on, and the page shows \"Price on request\"."
    links: ["r -> h", "h -> d", "h ..> p: expired", "h -> s"]
    hot: [p]
  - title: The tab's closed
    text: "net/http notices, and cancels the request's context. **All** the children are cancelled along with it."
    links: ["r ..> h: gone", "h ..> d: stop", "h ..> s: stop"]
    hot: [h, d, s]
  - title: Work saved
    text: "The database driver tells Postgres to break off the query. Without context, it would run to the end, for nobody, and precisely when everything's overloaded already."
    hot: [d]
:::

A child can never live **longer** than its parent. `WithTimeout(ctx, time.Hour)` in a request with 10 seconds has 10 seconds.

```go
func (s *Server) handle(w http.ResponseWriter, r *http.Request) {
	ctx, cancel := context.WithTimeout(r.Context(), 2*time.Second)
	defer cancel()

	tea, err := s.store.Tea(ctx, r.PathValue("id"))
	if errors.Is(err, context.DeadlineExceeded) {
		http.Error(w, "took too long", http.StatusGatewayTimeout)
		return
	}
	...
}
```

## Cancelling is a request

Nobody stops your goroutine by force. `ctx.Done()` is a channel that's closed, and you have to look:

```go
for _, line := range lines {
	if err := ctx.Err(); err != nil {
		return err
	}
	compute(line)
}
```

Functions from the library that wait (HTTP, database, `exec`) already do that, if you give them the context: `http.NewRequestWithContext`, `db.QueryContext`. A variant **without** context is a place that can't be stopped.

:::cards
title: House rules
items:
  - {front: "First parameter, called ctx", back: "func (s *Store) Tea(ctx context.Context, id string). Always, everywhere."}
  - {front: "Don't store it in a struct", back: "It belongs to one call, and not to an object that lives for a long time."}
  - {front: "Never nil", back: "If you don't have one yet: context.TODO(). It's a note to yourself."}
  - {front: "context.Background()", back: "Only at the very top: in main, and for jobs that belong to no request. In tests t.Context()."}
  - {front: "defer cancel()", back: "Directly under the creation. Otherwise a timer stays behind."}
:::

## Values in the context

`context.WithValue` exists, and is tempting. The rule: only things that **belong to the request and concern no logic**, a trace ID, the logged-in user. Never the database, never settings, never optional parameters. Those are invisible in the signature, and there's no compiler to tell you that they're missing.

:::sort
prompt: Does that belong in the context?
buckets: ["Yes", "No, as a parameter or field"]
items:
  - {text: "Trace ID", into: "Yes", why: "Travels everywhere, and decides nothing."}
  - {text: "The database connection", into: "No, as a parameter or field", why: "The function can't work without it. That has to be visible."}
  - {text: "The deadline", into: "Yes", why: "That's what it was built for."}
  - {text: "The ID of the tea you're looking for", into: "No, as a parameter or field", why: "That's the actual question to the function."}
:::

:::note
kind: tip
title: Why, actually?
text: |
  `context canceled` in the log says little. With `context.WithCancelCause` you can give a reason, `cancel(errors.New("a sibling failed"))`, and `context.Cause(ctx)` reads it out again. That saves a lot of guessing. And `context.WithoutCancel(ctx)` keeps the values but not the cancelling, for things that have to be finished after the answer.
:::

:::quiz
questions:
  - q: "Two cases in a select are ready at the same time. Which one runs?"
    options: ["The upper one", "Both", "One at random", "Neither"]
    answer: 3
    why: If one has to have priority, you check it beforehand in a select of its own.
  - q: "The parent context has 3 seconds left. You create a child with 10. How long does it live?"
    options: ["3 seconds at most", "10 seconds", "13 seconds", "Until cancel"]
    answer: 1
    why: Children end with their parent.
  - q: "A goroutine calculates in a loop and never looks at ctx. What happens on cancelling?"
    options: ["It's stopped", "It panics", "Its thread is ended", "Nothing, it goes on calculating"]
    answer: 4
    why: Cancelling closes a channel. Whoever doesn't look at it doesn't notice.
:::

:::video
youtube_id: uiUCIz-3CWM
title: This is the BEST Golang Context Package Tutorial
channel: Melkey
minutes: 12
why: "With a third-party service that's too slow, just as you'll meet it in real life."
:::

:::think
prompt: |
  Service A calls B with a timeout of 2 s, and B calls the database with a timeout of 5 s. Under load, everything gets slower and slower. Which connection is there, and what does context do about it across the border between services?
answer: |
  After 2 s A gives up and perhaps tries **again**. B knows nothing of that if it uses `context.Background()` with its own 5 s. So there are soon two or three queries in the database for each user, of which only the last one is of interest. The load rises, everything gets slower, still more timeouts: a spiral. If B uses `r.Context()`, `net/http` notices that A has closed the connection, and cancels. gRPC even sends the remaining time along with the call, so B knows from the start that it only has 1.8 s. With plain HTTP you can do that with a header of your own. The rule: timeouts have to get **shorter** on the way in, never longer, and every layer passes on the context it was given.
:::
