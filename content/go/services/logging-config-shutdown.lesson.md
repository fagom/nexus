---
title: Starting, reporting, stopping
level: intermediate
minutes: 12
summary: What separates a program from a service. Settings from outside, logs that a machine can read, and an ending at which no request gets lost.
outcomes:
  - Build a main that's short, testable and handles errors
  - Log in a structured way with slog
  - Shut a server down without losing requests
key_points:
  - main calls run, and run returns an error. So defers really run.
  - Read the settings once at the start, check them and fail straight away.
  - slog writes key and value. Log what you want to search for.
  - Shutdown waits for open requests, but not for your own goroutines.
references:
  - {kind: article, title: Structured Logging with slog, url: "https://go.dev/blog/slog", source: The Go blog, minutes: 9, why: "Why it was included in the standard library, and how it's built."}
  - {kind: video, title: "Graceful Shutdown in Go: Key Patterns you need to know!", url: "https://www.youtube.com/watch?v=UPVSeZXBTxI", source: Flo Woelki, minutes: 18, why: "With server, workers and database in the right order."}
  - {kind: video, title: "Go's Built-in Package for Better Logging (using slog)", url: "https://www.youtube.com/watch?v=_mqB7LLgwgs", source: Better Stack, minutes: 9, why: "Handler, groups and levels in nine minutes."}
  - {kind: article, title: "The Twelve-Factor App: Config", url: "https://12factor.net/config", source: Adam Wiggins, minutes: 2, why: "Why settings belong in environment variables."}
interview:
  - q: How do you shut a Go service down cleanly?
    level: intermediate
    a: signal.NotifyContext gives me a context that's cancelled on SIGTERM. Then I call srv.Shutdown with a time limit of its own. It closes the listening port and waits for open requests. After that, I wait for background workers, and last of all I close the database pool. In Kubernetes the readiness probe turns red a few seconds beforehand.
  - q: Why does the pattern of func main calling run exist?
    level: intermediate
    a: os.Exit and log.Fatal end the program without running any defers. If the real work is in run and it returns an error, everything's tidied up first, and only main calls os.Exit(1). In addition, tests can call run, with a context and settings of their own.
---
A shop. In the morning you check whether the till has change and the lights work, **before** you open the door. During the day you write down what's been sold. In the evening you lock the door from the inside, serve those who are still in it, and only then switch off the light.

Many programs switch off the light first.

## A short main

```go
func main() {
	if err := run(context.Background(), os.Getenv); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
```

Everything else is in `run`. Why? `log.Fatal` and `os.Exit` end **immediately**, and no `defer` runs. If `run` returns an error instead, all the defers in it have run. And a test can call `run`, with settings of its own.

## Settings

```go
type Config struct {
	Addr        string
	DatabaseURL string
	Timeout     time.Duration
}

func loadConfig(getenv func(string) string) (Config, error) {
	c := Config{
		Addr:        cmp.Or(getenv("ADDR"), ":8080"),
		DatabaseURL: getenv("DATABASE_URL"),
		Timeout:     5 * time.Second,
	}
	if c.DatabaseURL == "" {
		return c, errors.New("DATABASE_URL is missing")
	}
	return c, nil
}
```

`cmp.Or` takes the first value that isn't zero. Nice for defaults.

Three rules. **Once** at the start, and not with `os.Getenv` scattered all over the code. **Check** it at once: a service that doesn't start is noticed during the deployment, and one that fails at the first payment isn't. And **never** log the whole Config, since the password's in there.

## Logs for machines

```go
log := slog.New(slog.NewJSONHandler(os.Stdout, nil))
log.Info("order placed", "order_id", o.ID, "total", o.Total, "ms", d.Milliseconds())
```

```json
{"time":"2026-12-25T11:44:40.37+05:30","level":"INFO","msg":"order placed","order_id":"A-17","total":900,"ms":42}
```

:::compare
tabs:
  - label: Like this
    text: |
      `log.Info("order placed", "order_id", id, "user_id", uid)`

      The message is **always the same**. So you can count it, and search with `order_id = A-17`.
  - label: Not like this
    text: |
      `log.Info(fmt.Sprintf("User %s placed order %s", uid, id))`

      Each line is different. Whoever wants to count them needs a regular expression.
:::

- **Levels:** `Error` if someone has to look at it. `Warn` if it's unusual but dealt with. `Info` for what happens in the business. `Debug` is normally off. An `Error` that nobody ever looks at is a `Warn`.
- **Inherit fields:** `log := log.With("request_id", id)` puts it in every further line.
- **To stdout.** Where it goes from there is up to the environment.
- **Not in the log:** passwords, tokens, card numbers, whole request bodies. A type can protect itself with a method `LogValue()` that returns `[redacted]`.

## Closing properly

```go
func run(ctx context.Context, getenv func(string) string) error {
	ctx, stop := signal.NotifyContext(ctx, os.Interrupt, syscall.SIGTERM)
	defer stop()
	// load configuration, connect the pool, defer pool.Close()

	srv := &http.Server{Addr: cfg.Addr, Handler: s.Routes(), ReadHeaderTimeout: 5 * time.Second}
	errc := make(chan error, 1)
	go func() { errc <- srv.ListenAndServe() }()

	select {
	case err := <-errc:                  // the port's taken, for instance
		return err
	case <-ctx.Done():                   // SIGTERM
	}

	shutdownCtx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
	defer cancel()
	return srv.Shutdown(shutdownCtx)
}
```

:::slides
title: The right order
nodes:
  k: gateway 0,1.6 Kubernetes | SIGTERM
  s: server 4.8,1.6 Server
  w: worker 9.6,0 Workers
  d: db 9.6,3.2 Pool
frames:
  - title: Nobody new
    text: "Readiness goes red, and a few seconds later the load balancer sends nothing more. Then Shutdown closes the port."
    links: ["k ~> s: SIGTERM"]
    hot: [s]
  - title: Finish serving
    text: "Shutdown waits for open requests, at most for the time you've allowed. They still need the database."
    links: ["s -> d"]
    hot: [s, d]
  - title: The workers
    text: "Shutdown knows nothing about goroutines of your own. Cancel their context, and wait with a WaitGroup."
    links: ["s ~> w: stop"]
    hot: [w]
  - title: Last of all the pool
    text: "Only when nobody needs it any more. With defer it comes by itself: whatever was opened first is closed last."
    links: ["w -> d"]
    hot: [d]
:::

Note the detail with the context: for `Shutdown` you need a **fresh** one. The old one has been cancelled already, and with it, Shutdown would stop waiting immediately.

`ListenAndServe` always returns an error, after an orderly end `http.ErrServerClosed`. That one isn't a problem.

Open WebSockets and streams don't end on their own. They need a sign from you, through `srv.RegisterOnShutdown` for example.

:::order
prompt: What does run do from start to end?
items:
  - "Read and check the settings"
  - "Connect to the database"
  - "Start the server"
  - "Wait for SIGTERM"
  - "Stop accepting requests, and finish those under way"
  - "Wait for background work"
  - "Close the database pool"
why: Closing happens in the reverse order of opening. Whatever others depend on goes last.
:::

:::quiz
questions:
  - q: "Why not log.Fatal deep in the program?"
    options: ["It's slow", "It writes no text", "It isn't allowed in goroutines", "No defers run, and tests break off entirely"]
    answer: 4
    why: It calls os.Exit(1). Return errors, and only main ends the program.
  - q: "Which context belongs in srv.Shutdown?"
    options: ["A new one with a time limit", "The one cancelled by SIGTERM", "nil", "The one of the last request"]
    answer: 1
    why: The cancelled one would immediately stop the waiting.
  - q: "Which log line can you analyse best?"
    options: ["\"User 7 bought 3 teas\"", "\"bought 3 (7)\"", "msg = purchase, user_id = 7, qty = 3", "\"OK\""]
    answer: 3
    why: A fixed message and separate fields. That's how you count, filter and add up.
:::

:::video
youtube_id: UPVSeZXBTxI
title: "Graceful Shutdown in Go: Key Patterns you need to know!"
channel: Flo Woelki
minutes: 18
why: "Press Ctrl-C along with it, and see what each version loses."
:::

:::think
prompt: |
  After each deployment, a handful of users get a 502, though you're using `Shutdown` correctly. What's missing?
answer: |
  The **news** takes time. Kubernetes sends SIGTERM, and at the same time removes the pod from the list. But the load balancers only find out a few seconds later, and during this time they go on sending new connections to a port that you've already closed. So don't close the door immediately: on SIGTERM, first turn readiness red, keep on serving for about 5 to 10 seconds, and only then call `Shutdown`. A `preStop` with a `sleep` does the same from the outside. Kept-alive connections are the second source: the load balancer reuses one in the same moment as you close it. For that, your server's `IdleTimeout` should be **longer** than the load balancer's. And check that `terminationGracePeriodSeconds` is longer than everything together.
:::
