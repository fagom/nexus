---
title: Functions that say what went wrong
level: beginner
minutes: 12
summary: In Go, an error is an ordinary return value. That's more typing and less magic. Plus defer, the neatest way of tidying up.
outcomes:
  - Write functions with several return values and an error
  - Pass errors on with context
  - Use defer without falling into its traps
key_points:
  - The error comes back last, and you check it immediately.
  - Handle it or pass it on, but never both.
  - defer runs at the end of the function, whatever happens.
  - panic is for bugs, not for things that can be expected.
references:
  - {kind: article, title: Errors are values, url: "https://go.dev/blog/errors-are-values", source: Rob Pike, minutes: 7, why: "How to get rid of repeated checks with a little thought."}
  - {kind: article, title: "[ On | No ] syntactic support for error handling", url: "https://go.dev/blog/error-syntax", source: Robert Griesemer, minutes: 13, why: "Why the Go team decided in 2025 to leave it as it is, after years of suggestions."}
  - {kind: docs, title: Effective Go, url: "https://go.dev/doc/effective_go", source: The Go team, minutes: 73, why: "The sections on functions, defer and errors. Older, but still right."}
interview:
  - q: Why doesn't Go have exceptions?
    level: beginner
    a: The idea is that you should see in the code where something can fail. With exceptions, any line might leave the function, and the signature doesn't say so. In Go, the error's part of the return value and the caller has to decide. The price is a lot of repeated checking.
  - q: In which order do several defer statements run, and when are their arguments evaluated?
    level: intermediate
    a: In reverse order, the last one first, at the end of the function. The arguments are evaluated immediately, when the defer line is reached. If you need a later value, you put it in a closure, defer func() { ... }().
---
You send somebody to fetch milk. They come back with milk, or they come back and say: "Shut."

What they **don't** do is throw a red ball through the window, which someone three houses further on is supposed to catch. That's how exceptions feel to people who like Go.

## Two return values

```go
func ParsePrice(s string) (int, error) {
	n, err := strconv.Atoi(s)
	if err != nil {
		return 0, fmt.Errorf("price %q: %w", s, err)
	}
	if n < 0 {
		return 0, fmt.Errorf("price %q is negative", s)
	}
	return n, nil
}
```

`nil` means: no error. The caller asks at once:

```go
price, err := ParsePrice(input)
if err != nil {
	return err
}
```

You'll write these three lines very often. The Go team debated for years whether to shorten them, and in 2025 decided to leave it. The best counter-argument: you **see** every place where the function can end.

One habit makes it readable: the **success path stays on the left**. Error cases leave early, and the actual work isn't indented.

:::compare
tabs:
  - label: Nested
    text: |
      ```go
      if err == nil {
          if tea.Stock > 0 {
              if user.Active {
                  // here, far to the right, is the work
              }
          }
      }
      ```
  - label: Flat
    text: |
      ```go
      if err != nil {
          return err
      }
      if tea.Stock == 0 {
          return ErrSoldOut
      }
      if !user.Active {
          return ErrInactive
      }
      // here is the work
      ```
      You read down the left-hand side, and know what happens when all goes well.
:::

## Pass it on with context

"no such file or directory". Which file? Why was it needed? Each level adds what **it** knows:

:::slides
title: An error on its way up
nodes:
  o: worker 0,1.4 os.Open
  l: service 4.4,1.4 loadConfig
  s: service 8.8,1.4 startServer
  m: user 13.2,1.4 main
frames:
  - title: At the bottom
    text: "`open shop.yml: no such file or directory`. True, but without a connection to anything."
    hot: [o]
  - title: One level up
    text: "`fmt.Errorf(\"load config: %w\", err)`. The **%w** packs the original in, and it can be found again later on."
    links: ["o ~> l: err"]
    hot: [l]
  - title: Once more
    text: "`start server: load config: open shop.yml: no such file or directory`. A whole story in one line, without a stack trace."
    links: ["o -> l", "l ~> s: err"]
    hot: [s]
  - title: At the top
    text: "Here, and **only** here, it's logged. Whoever logs and also passes on finds the same error five times in the log."
    links: ["o -> l", "l -> s", "s ~> m: err"]
    hot: [m]
:::

Leave out "failed to" and "error while". If every level writes that, you read it four times.

## defer: tidy up, whatever happens

```go
f, err := os.Open(path)
if err != nil {
	return err
}
defer f.Close()
// however the function ends from here on, f gets closed
```

What belongs together stands together. Three things you should know:

:::cards
title: The rules of defer
items:
  - {front: "The last one first", back: "Like a pile of plates. Whatever was opened last is closed first. for i := range 3 { defer fmt.Print(i) } prints 2 1 0."}
  - {front: "Arguments are fixed immediately", back: "defer log(time.Since(start)) measures **now**, so practically 0. It should be defer func() { log(time.Since(start)) }()."}
  - {front: "At the end of the function, not of the block", back: "In a loop over 10,000 files, all of them stay open until the end. Move the inside of the loop into its own function."}
:::

## panic is the emergency brake

A `panic` stops everything, runs the defers and ends the program with a stack trace. It comes on its own with an index out of range or a nil pointer. Throw one yourself only for things that **can't** be, so for bugs.

`recover` in a defer catches one. You hardly need that yourself: `net/http` does it for each request, so that one bug doesn't bring down the whole server. But careful: that only applies to the handler's own goroutine. If you start another one in it and **that one** panics, the entire program goes.

:::sort
prompt: Return an error, or panic?
buckets: [error, panic]
items:
  - {text: "The file doesn't exist", into: error, why: "That happens in ordinary life."}
  - {text: "A fixed regular expression in the source code is invalid", into: panic, why: "A bug of the programmer's. regexp.MustCompile does exactly that, at the start."}
  - {text: "The database doesn't answer", into: error, why: "To be expected sooner or later."}
  - {text: "A user enters letters instead of a number", into: error, why: "Certainly."}
  - {text: "A switch reaches a case that can't exist", into: panic, why: "Better loud than wrong and silent."}
:::

:::quiz
questions:
  - q: "What's %w in fmt.Errorf good for?"
    options: ["It prints a warning", "It packs in the original error, so that it can be recognised later", "It writes to the log", "It's an old form of %v"]
    answer: 2
    why: errors.Is and errors.As look through the wrapping. With %v only the text would be left.
  - q: "A function logs an error and returns it as well. What's the problem?"
    options: ["It isn't allowed", "The error's lost", "It shows up several times in the log, once per level", "The program gets slow"]
    answer: 3
    why: Handle it or pass it on. Logging counts as handling.
  - q: "`defer fmt.Println(n)`, and afterwards n is changed from 1 to 2. What's printed?"
    options: ["1", "2", "Both", "Nothing"]
    answer: 1
    why: The arguments are evaluated at the defer line.
:::

:::read
title: Errors are values
url: https://go.dev/blog/errors-are-values
source: Rob Pike
minutes: 7
why: "An elegant example of how ten checks turn into one."
:::

:::think
prompt: |
  A function writes a report into a file, with `defer f.Close()`, and returns `nil`. Very rarely the file's incomplete, and nobody was told about an error. How's that possible?
answer: |
  `Close` returns an error too, and here it's thrown away. With writing, that matters: with some file systems (network drives above all) it's only on closing that you find out that the disk is full or something couldn't be written. If there's a `bufio.Writer` in between, there's a second suspect: without `Flush()` the last piece stays in memory, and `f.Close()` knows nothing about it. For **reading**, `defer f.Close()` is fine. For writing, close explicitly at the end and check: `return f.Close()`, or collect the error in a named return value inside the defer. And if it has to survive a power cut, `f.Sync()` before that.
:::
