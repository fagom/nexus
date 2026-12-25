---
title: Tests without a framework
level: intermediate
minutes: 13
summary: The test tool is built in, and tables make it powerful. Plus fuzzing, which thinks up inputs for you, and synctest, which turns an hour into a microsecond.
outcomes:
  - Write table tests with subtests
  - Test handlers, time and concurrency without waiting
  - Find surprising inputs by fuzzing
key_points:
  - A test is a function with t. Nothing to install.
  - One table, many cases. A new case is one line.
  - A good failure says input, result and expectation.
  - synctest makes time artificial, so tests with timeouts are quick and never flaky.
references:
  - {kind: docs, title: "Go Wiki: TableDrivenTests", url: "https://go.dev/wiki/TableDrivenTests", source: Go wiki, minutes: 4, why: "The pattern with all its variants."}
  - {kind: docs, title: "Tutorial: Getting started with fuzzing", url: "https://go.dev/doc/tutorial/fuzz", source: The Go team, minutes: 16, why: "Finds a genuine bug in a harmless function, step by step."}
  - {kind: article, title: Testing concurrent code with testing/synctest, url: "https://go.dev/blog/synctest", source: The Go blog, minutes: 10, why: "How the bubble with its own clock works."}
  - {kind: video, title: "GopherCon 2017: Advanced Testing with Go", url: "https://www.youtube.com/watch?v=8hQG7QlcLBk", source: Mitchell Hashimoto, minutes: 45, why: "From the founder of HashiCorp. Old, and still the best talk on it."}
interview:
  - q: How do you test an HTTP handler in Go?
    level: intermediate
    a: With httptest. I create a request with httptest.NewRequest and a recorder, call ServeHTTP on the router and check status and body. No port and no network is needed. The database behind it is a small interface that I replace with something in memory, or in integration tests a real Postgres in a container.
  - q: How do you test code that waits an hour before trying again?
    level: advanced
    a: Without waiting. With testing/synctest, the test runs in a bubble with its own clock. As soon as all goroutines in it are blocked, the clock jumps to the next event. So the hour passes at once and the test is exact as well, without any tolerance. Before that you had to pass in a clock as a dependency.
---
A smoke detector has a small button. You press it, it beeps, done. Nobody assembles a laboratory for it.

Testing in Go is the same: a file ending in `_test.go`, a function beginning with `Test`, `go test`. The rest is ordinary Go.

## One table, many cases

```go
func TestSlug(t *testing.T) {
	tests := map[string]struct{ in, want string }{
		"simple": {"Green Tea", "green-tea"},
		"spaces": {"  Assam ", "assam"},
		"double": {"Green  Tea", "green-tea"},
	}
	for name, tc := range tests {
		t.Run(name, func(t *testing.T) {
			if got := Slug(tc.in); got != tc.want {
				t.Errorf("Slug(%q) = %q, want %q", tc.in, got, tc.want)
			}
		})
	}
}
```

```text
--- FAIL: TestSlug (0.00s)
    --- PASS: TestSlug/simple (0.00s)
    --- PASS: TestSlug/spaces (0.00s)
    --- FAIL: TestSlug/double (0.00s)
        slug_test.go:14: Slug("Green  Tea") = "green--tea", want "green-tea"
```

The message says everything: **what went in, what came out, what should have**. You don't have to open the test to understand the mistake. And `go test -run TestSlug/double` runs just this one.

A nice side effect: because a map's order changes, tests that secretly depend on each other are found out.

`t.Errorf` notes it and goes on. `t.Fatalf` stops, for when there's no point in continuing. There's no `assert` in the standard library. `testify` is popular, and `cmp.Diff` from Google shows the differences in large structs. An `if` is enough surprisingly often.

## Handlers without a network

```go
func TestGetTea(t *testing.T) {
	srv := NewServer(memStore{"1": {Name: "Assam", Price: 450}}, slog.New(slog.DiscardHandler))

	rec := httptest.NewRecorder()
	srv.Routes().ServeHTTP(rec, httptest.NewRequest("GET", "/teas/9", nil))

	if rec.Code != http.StatusNotFound {
		t.Errorf("status = %d, want 404", rec.Code)
	}
}
```

It goes through the complete router, with middleware and all. In microseconds.

:::slides
title: Where the pieces are replaced
nodes:
  t: user 0,1.4 Test
  r: gateway 4.4,1.4 Router
  h: service 8.8,1.4 Handler
  m: doc 13.2,0 memStore
  p: db 13.2,2.8 Postgres
frames:
  - title: Quick
    text: "The database is a map. A hundred of those run in a blink. It tests your logic, the status codes and the JSON."
    links: ["t ~> r", "r ~> h", "h ~> m"]
    hot: [m]
  - title: Genuine
    text: "But a map doesn't know SQL. For the Store itself you want a real Postgres in a container. Fewer tests, slower, and indispensable."
    links: ["t ~> r", "r ~> h", "h ~> p"]
    hot: [p]
:::

Useful along the way: `t.Helper()` in helper functions, so that the error shows the caller's line. `t.Cleanup(f)` for tidying up. `t.TempDir()` for a folder that disappears by itself. `t.Context()`, which is cancelled at the end of the test. `t.Parallel()` if the tests may run side by side.

## An hour in no time

This used to be the reason for slow and flaky tests: waiting.

```go
func TestTimeout(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		start := time.Now()
		ctx, cancel := context.WithTimeout(t.Context(), time.Hour)
		defer cancel()

		<-ctx.Done()

		if d := time.Since(start); d != time.Hour {
			t.Error(d)
		}
	})
}
```

```text
slug_test.go: waited 1h0m0s
--- PASS: TestTimeout (0.00s)
```

An hour, in 0.00 seconds, and **exactly** an hour. In the bubble there's a clock of its own. When all the goroutines are waiting, it jumps ahead. So no more `time.Sleep(100 * time.Millisecond)` and hoping that that's enough on the slow build server.

## Let the computer think up the inputs

You test what you've thought of. Bugs are in what you haven't:

```go
func FuzzSlug(f *testing.F) {
	f.Add("Green Tea")
	f.Fuzz(func(t *testing.T, s string) {
		once := Slug(s)
		if twice := Slug(once); twice != once {
			t.Errorf("%q → %q → %q", s, once, twice)
		}
	})
}
```

`go test -fuzz FuzzSlug` tried around 80,000 inputs per second for me. Since you don't know the right result for a random input, you check a **property**: applying it twice changes nothing. Packing and unpacking gives the original. It never crashes. If it finds something, it saves the input as a file, and from then on it's an ordinary test case.

:::sort
prompt: Which tool?
buckets: [Table test, synctest, Fuzzing, Benchmark]
items:
  - {text: "Five known price rules", into: Table test, why: "Input, expectation, done."}
  - {text: "A cache whose entries expire after 10 minutes", into: synctest, why: "Without waiting for ten minutes."}
  - {text: "A parser for a file format that strangers send in", into: Fuzzing, why: "That's exactly where the inputs are that nobody thinks of."}
  - {text: "Is the new version really faster?", into: Benchmark, why: "func BenchmarkX(b *testing.B) { for b.Loop() { ... } }, and compare several runs with benchstat."}
:::

:::note
kind: tip
title: In the pipeline
text: |
  `go test -race ./...` also looks for data races. It takes several times as long, and it's worth it. `-count=1` bypasses the cache, `-shuffle=on` mixes up the order, and `-cover` shows how much is covered. Take the number as a hint, and not as a goal.
:::

:::quiz
questions:
  - q: "What belongs in a good failure message?"
    options: ["Only \"failed\"", "The date", "Input, actual result and expected result", "The whole stack trace"]
    answer: 3
    why: Then you can often repair it without opening the test.
  - q: "How does synctest make an hour pass in no time?"
    options: ["It uses an artificial clock that jumps as soon as everyone's waiting", "It shortens all the timeouts by a fixed factor", "It skips the test", "It runs several tests at once"]
    answer: 1
    why: So the result is exact, and doesn't depend on how fast the computer is.
  - q: "What do you check in a fuzz test, when you don't know the correct answer?"
    options: ["Nothing", "Whether it's fast enough", "The last known answer", "A property that must always hold"]
    answer: 4
    why: For example that decoding what's been encoded gives the original again.
:::

:::video
youtube_id: 8hQG7QlcLBk
title: GopherCon 2017 - Advanced Testing with Go
channel: Gopher Academy
minutes: 45
why: "Table tests, golden files, test helpers, and how to build code so that it can be tested."
:::

:::think
prompt: |
  A function sends a reminder three days before a contract expires, using `time.Now()`. How do you test 29 February and the change of clocks?
answer: |
  With synctest you can jump ahead, but its clock begins at a fixed date (1 January 2000). For certain **calendar days** it's simpler to cut the function up. The arithmetic doesn't need the clock at all: `func remindAt(expires time.Time) time.Time`. For that, a table is enough, with 29 February, the turn of the year and the night on which the clocks change (3 days are not always 72 hours, and so `AddDate(0, 0, -3)` instead of `Add(-72 * time.Hour)`). What's left is a thin shell that fetches the time and sends. The pattern goes far beyond time: the difficult part takes everything as a parameter, and does nothing but calculate.
:::
