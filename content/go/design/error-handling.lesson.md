---
title: Errors that somebody can use
level: intermediate
minutes: 12
summary: An error has two readers, a program that has to decide what to do, and a person at night with a log. Design it for both.
outcomes:
  - Choose between a sentinel, a type and a plain text error
  - Recognise wrapped errors with errors.Is and errors.AsType
  - Translate internal errors at the edge into answers for users
key_points:
  - Never compare error texts. Use errors.Is or errors.AsType.
  - A sentinel says what kind. A type also carries data.
  - Wrapping with %w makes the inner error part of your public promise.
  - Inside precise, outside harmless. Details belong in the log.
references:
  - {kind: article, title: Working with Errors in Go 1.13, url: "https://go.dev/blog/go1.13-errors", source: The Go blog, minutes: 10, why: "The foundations of wrapping, by those who introduced it."}
  - {kind: video, title: 5 Levels of Go Error Handling, url: "https://www.youtube.com/watch?v=y5utZCeHys0", source: RageCageCodes, minutes: 19, why: "From the simplest to a complete design, one level at a time."}
  - {kind: article, title: "100 Go Mistakes and How to Avoid Them", url: "https://100go.co/", source: Teiva Harsanyi, minutes: 86, why: "Read the ones on error management, numbers 48 to 54."}
interview:
  - q: When do you use a sentinel error and when an error type?
    level: intermediate
    a: A sentinel such as ErrNotFound if the caller only needs to know what kind of case it is. A type if they also need data, for instance which field was invalid or how long to wait. And if nobody needs to distinguish it at all, a plain fmt.Errorf is enough. I start with the plain one, since everything else becomes a promise.
  - q: What's the difference between %w and %v in fmt.Errorf?
    level: intermediate
    a: Both put the text in. Only %w keeps the original inside, so that errors.Is and errors.As find it. That's a decision about the interface. If I wrap a pgx error, callers may start depending on it, and I can't change the database unnoticed. At such borders I translate into my own error instead.
---
You call the garage. "Your car can't be repaired today." Fine, but what now? Come back tomorrow? Order a part? Buy a new car?

A good error answers exactly that. And for the mechanic, there's another note in the workshop with the details.

## Three kinds

:::compare
tabs:
  - label: Just a text
    text: |
      ```go
      return fmt.Errorf("read header: %w", err)
      ```
      Nobody needs to **distinguish** it. That's the most common case, and the best place to begin.
  - label: Sentinel
    text: |
      ```go
      var ErrNotFound = errors.New("not found")
      ```
      The caller wants to know **what kind** it is, and nothing else.

      ```go
      if errors.Is(err, ErrNotFound) { ... }
      ```
  - label: Type
    text: |
      ```go
      type LimitError struct{ RetryAfter time.Duration }

      func (e *LimitError) Error() string {
          return fmt.Sprintf("try again in %s", e.RetryAfter)
      }
      ```
      The caller needs **data** from it.

      ```go
      if le, ok := errors.AsType[*LimitError](err); ok {
          time.Sleep(le.RetryAfter)
      }
      ```
:::

`errors.AsType` is new since 1.26. In older code you'll see `errors.As`, with a variable declared beforehand. It does the same.

## Looking through the wrapping

```go
_, err := os.Open("nope.txt")
err = fmt.Errorf("load config: %w", err)

err == fs.ErrNotExist             // false
errors.Is(err, fs.ErrNotExist)    // true
```

:::slides
title: errors.Is unpacks
nodes:
  a: doc 0,1.4 Wrapped | "load config"
  b: doc 5,1.4 PathError | nope.txt
  c: doc 10,1.4 ErrNotExist
frames:
  - title: Is it the outermost one?
    text: "The error from fmt.Errorf isn't fs.ErrNotExist. So a comparison with == ends here, with false."
    hot: [a]
  - title: Look inside
    text: "errors.Is asks: \"Do you have something in you?\" A PathError. Is that it? No. errors.AsType[*fs.PathError] would stop here, and hand you the path."
    links: ["a ~> b: Unwrap"]
    hot: [b]
  - title: Further in
    text: "And in there's ErrNotExist. Found: true."
    links: ["a -> b", "b ~> c: Unwrap"]
    hot: [c]
:::

An error may also have **several** inside. `errors.Join(err1, err2)` combines them, for instance if you check all the fields of a form and don't want to stop at the first mistake. `errors.Is` then looks in every branch.

:::note
kind: warning
title: Never look at the text
text: |
  `strings.Contains(err.Error(), "not found")` works until somebody improves the wording. That's how a harmless correction breaks another service. If a library gives you nothing but text, hide the check in **one** function, with a test for it.
:::

## Wrapping is a promise

If your package `order` wraps a database error with `%w`, a caller can write `errors.Is(err, pgx.ErrNoRows)`. From then on you can no longer change databases without breaking them.

So **translate at the border**:

```go
func (s *Store) Order(ctx context.Context, id string) (Order, error) {
	o, err := s.query(ctx, id)
	if errors.Is(err, pgx.ErrNoRows) {
		return Order{}, fmt.Errorf("order %s: %w", id, ErrNotFound)   // mine
	}
	if err != nil {
		return Order{}, fmt.Errorf("order %s: %w", id, err)
	}
	return o, nil
}
```

The layers above only know `ErrNotFound`. Whether Postgres, a file or a different service is behind it isn't their concern.

## At the edge: two readers

In the HTTP handler an error turns into an answer. In **one** place, not in thirty:

```go
func (s *Server) fail(w http.ResponseWriter, r *http.Request, err error) {
	switch {
	case errors.Is(err, ErrNotFound):
		http.Error(w, "no such order", http.StatusNotFound)
	case errors.Is(err, context.Canceled):
		// the user has gone. Nothing to answer
	default:
		s.log.ErrorContext(r.Context(), "request failed", "err", err)
		http.Error(w, "internal error", http.StatusInternalServerError)
	}
}
```

The user gets: "internal error". The log gets: `order 42: connect to 10.0.3.7:5432: connection refused`. Never the other way round. Internal addresses, table names and SQL are a gift to an attacker.

:::sort
prompt: Who should see it?
buckets: [The user, Only the log]
items:
  - {text: "\"The field email is missing an @\"", into: The user, why: "They can correct it."}
  - {text: "\"pq: relation orders_v2 does not exist\"", into: Only the log, why: "Useless to the user, and revealing."}
  - {text: "\"Too many requests, please wait 30 seconds\"", into: The user, why: "They know what to do."}
  - {text: "\"dial tcp 10.0.3.7:5432: connection refused\"", into: Only the log, why: "Valuable for you at night."}
  - {text: "A request ID", into: The user, why: "And in the log too. That's how you find the matching line when somebody gets in touch."}
:::

## Is it worth trying again?

A distinction that's nearly always missing: **temporary** or **final**. A timeout, a 503: again, with a growing pause. "Card expired": never again. If you have callers that repeat things, tell them, for example with a type like `LimitError` above. Otherwise everyone repeats everything, and a small fault turns into a big one.

:::quiz
questions:
  - q: "err was wrapped with %w. How do you check for ErrNotFound?"
    options: ["err == ErrNotFound", "err.Error() == \"not found\"", "errors.Is(err, ErrNotFound)", "err.(ErrNotFound)"]
    answer: 3
    why: Only errors.Is looks through the wrapping.
  - q: "Why translate pgx.ErrNoRows into your own ErrNotFound?"
    options: ["So that callers don't depend on the database", "It's faster", "pgx demands it", "Otherwise it won't build"]
    answer: 1
    why: What you hand out, others will use. Your own error stays the same if the database changes.
  - q: "Which kind fits if the caller needs the waiting time?"
    options: ["Text", "Sentinel", "panic", "A type of its own with a field for it"]
    answer: 4
    why: A sentinel can't carry data.
:::

:::video
youtube_id: y5utZCeHys0
title: 5 Levels of Go Error Handling
channel: RageCageCodes
minutes: 19
why: "You'll recognise at which level your current project is."
:::

:::think
prompt: |
  An order is saved (works), then the payment is made (works), then the confirmation email is sent (fails). What should `PlaceOrder` return?
answer: |
  If it returns an error, the caller believes that **nothing** happened, and tries again: a second order, a second payment. If it returns `nil`, nobody finds out about the email. The question is what the caller can **do** with it. The order's valid, so for the customer it's a success: `nil`. The missing email is a matter for the inside: log it, and above all make sure that it's caught up on. The clean solution makes it a job in a queue, written in the same transaction as the order. Then the email can fail ten times without `PlaceOrder` ever noticing. So sometimes the best error handling is to change what belongs together.
:::
