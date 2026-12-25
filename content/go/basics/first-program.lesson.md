---
title: Your first program in Go
level: beginner
minutes: 11
summary: Go is small on purpose. You'll write a program, build a single file from it that runs anywhere, and see what the language left out and why.
outcomes:
  - Write, run and build a small program
  - Read the basic syntax without a manual
  - Say when Go is a good choice and when it isn't
key_points:
  - The result is one file with everything in it. No interpreter, nothing to install.
  - gofmt decides on the formatting, so nobody argues about it.
  - Unused variables and imports are errors, and not warnings.
  - There's one loop, for. There are no classes and no exceptions.
references:
  - {kind: course, title: A Tour of Go, url: "https://go.dev/tour/", source: The Go team, why: "In the browser, with code to run. The best second step after this lesson."}
  - {kind: code, title: Go by Example, url: "https://gobyexample.com/", source: Mark McGranaghan and Eli Bendersky, why: "A short, complete program for every topic. Keep it open next to you."}
  - {kind: video, title: Go in 100 Seconds, url: "https://www.youtube.com/watch?v=446E-r0rXHI", source: Fireship, minutes: 3, why: "The whole flavour of it in two and a half minutes."}
interview:
  - q: What do you like about Go, and what don't you?
    level: beginner
    a: I like that it's small, builds in a moment, delivers a single file and has concurrency built in. Other people's code reads like my own. What I like less is the many repeated error checks, and that the type system can express less than Rust's or TypeScript's. For network services and tools it's a good trade.
  - q: Why does the compiler refuse unused variables?
    level: beginner
    a: Because they're often a typo or a leftover, for instance a second err that shadows the first. Go doesn't have warnings, on the reasoning that people learn to overlook them. Either something matters and is an error, or it doesn't and isn't mentioned.
---
Many languages are like a Swiss army knife with forty blades. Go is a good kitchen knife. You sometimes miss the corkscrew. But everybody in the kitchen can use it, and it's always sharp.

Three people at Google designed it from 2007 on, partly because they were tired of waiting for large C++ programs to build. You notice that to this day.

## The program

```go
package main

import "fmt"

func main() {
	teas := []string{"Assam", "Darjeeling", "Sencha"}

	for i, name := range teas {
		fmt.Printf("%d. %s\n", i+1, name)
	}
}
```

```text
$ go run .
1. Assam
2. Darjeeling
3. Sencha
```

Piece by piece:

- `package main` with `func main()` is the program's entrance. Everything else is a library.
- `:=` creates a new variable, and Go works out the type. `=` changes an existing one.
- `range` gives you the position and the value. If you don't need one, write `_`.
- No semicolons, no brackets around conditions, but always curly ones.

`for` is the **only** loop, and can do everything:

```go
for i := range 3 { }          // 0, 1, 2
for n < 100 { n *= 2 }        // a "while"
for { }                       // for ever
```

## From source to server

:::slides
title: What go build does
nodes:
  s: doc 0,1.5 Source | *.go
  g: worker 4.4,1.5 go build
  b: service 8.8,1.5 One file | 9.5 MB
  a: server 13.2,0 Linux server
  c: service 13.2,3 Container | empty image
frames:
  - title: Building
    text: "Half a second for my little web service with JSON and logging. The second time it's even quicker, because unchanged packages come from a cache."
    links: ["s ~> g", "g ~> b"]
    hot: [b]
  - title: For another computer
    text: "`GOOS=linux GOARCH=amd64 go build` on a Mac creates a file for Linux. Nothing to install for that."
    links: ["g -> b", "b ~> a"]
    hot: [a]
  - title: Into an empty container
    text: "Everything's in there, even the memory management. So the container needs no operating system around it, and hardly anything that could have security holes."
    links: ["g -> b", "b ~> c"]
    hot: [c]
:::

That's one of the reasons why Docker, Kubernetes, Terraform and Prometheus are written in Go. Copy one file, start it, done.

## The tools come with it

:::cards
title: All in the go command
items:
  - {front: "go run .", back: "Build and start straight away. For trying things out."}
  - {front: "go build", back: "Create the finished file."}
  - {front: "go test ./...", back: "Run all the tests. The three dots mean: this folder and everything below it."}
  - {front: "gofmt", back: "Formats the code. There's exactly **one** style, and your editor does it when saving."}
  - {front: "go vet", back: "Finds things that build but are probably wrong."}
  - {front: "go fix", back: "Brings old code up to today's idioms. Rebuilt in version 1.26."}
  - {front: "go doc fmt.Printf", back: "The manual, in the terminal."}
:::

`gofmt` is more important than it sounds. All Go code in the world looks the same. After two weeks you can read any project.

## Strict in unusual places

```go
func main() {
	price := 450
	total := 0
	fmt.Println(total)
}
```

```text
./main.go:4:2: declared and not used: price
```

That isn't a warning. It doesn't build. At first it's annoying when you just want to try something out (`_ = price` helps). Later you'll be glad, since it often catches a genuine mistake.

Something else is strict: **capital letters decide on visibility**. `Price` can be seen by other packages, `price` can't. There are no words like `public` or `private`.

## What isn't there

:::sort
prompt: Is it in Go?
buckets: ["In Go", "Not in Go"]
items:
  - {text: "Classes and inheritance", into: "Not in Go", why: "Instead there are structs with methods, and interfaces."}
  - {text: "Exceptions with try and catch", into: "Not in Go", why: "Errors are ordinary return values."}
  - {text: "Several return values", into: "In Go", why: "func find(id string) (Tea, error)"}
  - {text: "Generics", into: "In Go", why: "Since 1.18, and since 1.27 for methods as well."}
  - {text: "Automatic memory management", into: "In Go", why: "A garbage collector with very short pauses."}
  - {text: "The ternary operator, a ? b : c", into: "Not in Go", why: "You write an if. The authors found that it was abused too often."}
:::

This isn't an oversight. The authors asked about each feature whether it's worth everybody having to learn it.

:::compare
tabs:
  - label: Good for
    text: |
      - Network services and APIs
      - Command-line tools
      - Infrastructure: proxies, agents, operators
      - Anything that does many things at once
      - Teams in which people come and go
  - label: Less good for
    text: |
      - Data analysis and machine learning (Python has the libraries)
      - User interfaces
      - Hard real-time, or the last few percent of speed (Rust, C++)
      - Problems that call for very expressive types
:::

:::quiz
questions:
  - q: "What do you need on a server to run a finished Go program?"
    options: ["The Go tools", "Nothing but the file itself", "A virtual machine such as the JVM", "The go.mod file"]
    answer: 2
    why: Everything's in the file, including the runtime.
  - q: "How do you make a function visible for other packages?"
    options: ["Its name begins with a capital letter", "With the word public", "With export", "They always all are"]
    answer: 1
    why: Println is visible, and println with a small letter wouldn't be, seen from another package.
  - q: "What's the difference between := and =?"
    options: ["None", "= is faster", ":= is only for numbers", ":= creates a new variable, = changes an existing one"]
    answer: 4
    why: That's why := in an inner block can accidentally create a second variable with the same name.
:::

:::video
youtube_id: 446E-r0rXHI
title: Go in 100 Seconds
channel: Fireship
minutes: 3
why: "A quick tour of what the next lessons are about."
:::

:::think
prompt: |
  Your team has a Python service that converts pictures, and it's too slow. Someone suggests rewriting it in Go. Which questions do you ask first?
answer: |
  Where does the time go? Libraries for pictures such as Pillow do their heavy work in C already. If 90 percent happens in there, Go changes little. If it's the network or the storage, nothing at all. It's different if the service **runs many jobs at once**, and Python's lock or memory per process are the limit, or if starting takes too long. Then measure: a small prototype with one typical picture takes a day. And ask who'll look after it: a second language costs the team something every week. Sometimes "four more processes" is the better answer.
:::
