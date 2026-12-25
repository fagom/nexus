---
title: Go in the interview
level: advanced
minutes: 13
summary: The questions that nearly always come, good answers in two sentences each, and the live task with goroutines. A round-up of the whole course.
outcomes:
  - Answer the twelve most common Go questions briefly and correctly
  - Predict the output of tricky snippets
  - Build a concurrent program live without leaving out the ending
key_points:
  - First the short answer, then an example, then a limit.
  - Say how each goroutine ends before anybody asks.
  - Think aloud, and begin with the simple solution without concurrency.
  - '"I would measure that" is a good answer if you can also say how.'
references:
  - {kind: article, title: 100 Go Mistakes and How to Avoid Them, url: "https://100go.co/", source: Teiva Harsanyi, minutes: 86, why: "Go through the list. For each one that surprises you, write a program of five lines."}
  - {kind: video, title: "7 common mistakes in Go and when to avoid them", url: "https://www.youtube.com/watch?v=29LLRKIL_TI", source: Steve Francia, minutes: 28, why: "By someone from the Go world who's written many of the well-known tools."}
  - {kind: docs, title: Go FAQ, url: "https://go.dev/doc/faq", source: The Go team, minutes: 65, why: "The why behind it. That's exactly what experienced interviewers ask about."}
interview:
  - q: Write a function that fetches a list of URLs concurrently, at most ten at a time, and stops at the first error.
    level: advanced
    a: errgroup.WithContext, SetLimit(10), and for every URL a g.Go that builds a request with the context, closes the body and writes the result into its own place in a slice. At the end g.Wait. I say aloud that a timeout per request is missing, and that with "as many as possible" I'd store errors per place instead of returning them.
  - q: What's the largest weakness of Go, in your opinion?
    level: intermediate
    a: The type system can't rule out much. nil pointers, forgotten cases in a switch and ignored errors only show up at run time or in the linter. I make up for that with exhaustive checks in the linter, tests with the race detector and small interfaces. For a service with a lot of network and changing teams, I'd still choose it.
---
A driving test. Nobody asks you to recite the engine. They want to see whether you look in the mirror before you pull out.

In a Go interview, the mirror is: **"And how does this goroutine end?"**

## The short questions

Turn each one over only once you've answered it aloud:

:::cards
title: Two sentences are enough
items:
  - {front: "Slice or array?", back: "An array has a fixed length that's part of its type. A slice is a window onto one, with pointer, length and capacity, and is used practically everywhere."}
  - {front: "What does make do, and what does new?", back: "make prepares slices, maps and channels for use. new gives a pointer to a zero value, and since 1.26 to a given one as well."}
  - {front: "Is Go call by value or by reference?", back: "Always by value. With slices, maps and channels, the small header's copied, which points to the same data."}
  - {front: "Can you compare two slices with ==?", back: "No, only with nil. slices.Equal does it."}
  - {front: "What's a nil interface?", back: "One without type and without value. With a nil pointer in it, it isn't nil."}
  - {front: "Buffered or unbuffered?", back: "Unbuffered means handing over in person. Buffered decouples, up to its size."}
  - {front: "What does defer in a loop do?", back: "It collects, and only runs at the end of the function. With files, that leaves all of them open."}
  - {front: "Mutex or channel?", back: "Protect state: mutex. Hand something over or signal: channel."}
  - {front: "What's a rune?", back: "An int32 with a Unicode character. A string consists of bytes."}
  - {front: "How big is a goroutine?", back: "It begins at around 2 KB, and its stack grows as needed."}
  - {front: "Why's the order of a map random?", back: "On purpose, so that nobody relies on it."}
  - {front: "What does GOMAXPROCS mean?", back: "How many threads run Go code at the same time. The number of cores, and since 1.25 also the container's CPU limit."}
:::

## What does it print?

Popular, and good practice. Think first, then turn the card over:

:::cards
title: Four snippets
items:
  - {front: "a := []int{1,2,3}; b := a[:2]; b = append(b, 9); fmt.Println(a)", back: "**[1 2 9]**. b still had room in a's array, so append wrote into it."}
  - {front: "for i := range 3 { defer fmt.Print(i) }", back: "**210**. The last one first."}
  - {front: "var m map[string]int; fmt.Println(m[\"x\"]); m[\"x\"] = 1", back: "**0**, and then a panic. Reading from a nil map is fine, writing isn't."}
  - {front: "ch := make(chan int); ch <- 1; fmt.Println(<-ch)", back: "**fatal error: all goroutines are asleep - deadlock!** Nobody's there to receive. With make(chan int, 1), it prints 1."}
:::

## The live task

"Fetch these URLs concurrently and give me the results." It nearly always comes in some form. This is how you could go about it:

:::order
prompt: In which order do you work?
items:
  - "Ask: how many, is the order important, what should happen on an error?"
  - "Write the simple version, one after the other"
  - "Pull the work into its own function, with ctx and error"
  - "Add concurrency, with a limit"
  - "Say how everything ends, on success, error and cancelling"
  - "Name what's missing: timeouts, retries, tests"
why: After the second step you already have something that works. Whoever begins with channels often has nothing that builds after twenty minutes.
:::

```go
func FetchAll(ctx context.Context, urls []string) ([]string, error) {
	bodies := make([]string, len(urls))
	g, ctx := errgroup.WithContext(ctx)
	g.SetLimit(10)
	for i, url := range urls {
		g.Go(func() error {
			body, err := fetch(ctx, url)
			if err != nil {
				return fmt.Errorf("fetch %s: %w", url, err)
			}
			bodies[i] = body        // everyone has their own place
			return nil
		})
	}
	return bodies, g.Wait()
}
```

If only the standard library is allowed: a channel as a counter for the limit, `sem := make(chan struct{}, 10)`, a WaitGroup, and an error slice. Practise that version too. It's asked for just as often.

:::compare
tabs:
  - label: What's watched
    text: |
      - Is there a limit?
      - Does every goroutine end, even on an error?
      - Is the context passed on?
      - Is `resp.Body` closed?
      - Is shared data protected, or does everybody have their own place?
      - Do you check errors, and add context?
  - label: What costs points
    text: |
      - `time.Sleep` to wait for goroutines
      - A goroutine for each element without a limit
      - `append` from several goroutines
      - `close` by the receiver
      - Silence for five minutes
:::

## The open questions

"Why Go?" "Tell us about a bug." "What would you change?" Here you need **your own** example. Prepare two: a concurrency bug you've found, with how you found it (`-race`, the goroutine profile), and a decision in which you left something out (no framework, no interface), with the reasoning.

And if you don't know something: "I'm not certain. I'd try it out with a five-line program." Then say what you expect. That's how people work in real life, and interviewers know it.

:::sort
prompt: How does it sound?
buckets: [Convincing, Weak]
items:
  - {text: "\"Channels are always better than mutexes, that's idiomatic.\"", into: Weak, why: "A proverb instead of a thought. For a counter, a mutex or atomic is simpler and faster."}
  - {text: "\"I'd begin with a mutex, and only look at RWMutex if the profile shows waiting.\"", into: Convincing, why: "Simple first, then measured."}
  - {text: "\"Go is fast because it's compiled.\"", into: Weak, why: "Half the story. For services, cheap goroutines and few allocations usually matter more."}
  - {text: "\"This goroutine ends when in is closed, and that's done by the caller.\"", into: Convincing, why: "You've looked in the mirror."}
:::

:::quiz
questions:
  - q: "`s := []int{1,2,3}; f(s)`, and f does s[0] = 9 and then s = append(s, 4). What's s for the caller?"
    options: ["[1 2 3]", "[9 2 3]", "[9 2 3 4]", "It doesn't build"]
    answer: 2
    why: The elements are shared. Length and pointer are a copy, and the caller sees nothing of the append.
  - q: "What's the best first step in the live task?"
    options: ["A worker pool with three channels", "Start with the tests of the HTTP client", "Clarify the questions, then a version that works one after the other", "Set GOMAXPROCS"]
    answer: 3
    why: Then you've something that works, and can build on it calmly.
  - q: "Which phrase shows most clearly that somebody has experience with goroutines?"
    options: ["\"I'll start one for each element\"", "\"Goroutines are lightweight\"", "\"I'll put in a Sleep, to be safe\"", "\"It ends when the context is cancelled or the channel's closed\""]
    answer: 4
    why: Starting them is easy. Thinking about the end is the craft.
:::

:::video
youtube_id: 29LLRKIL_TI
title: 7 common mistakes in Go and when to avoid them by Steve Francia (Docker)
channel: AI Council
minutes: 28
why: "Older, but the seven mistakes are still the ones that interviewers ask about."
:::

:::think
prompt: |
  Practise this one with a clock, 20 minutes: "Build a rate limiter in Go that allows 100 requests per second per user." Which questions do you ask, what do you begin with, and what do you mention at the end?
answer: |
  **Questions:** one server or several? Exactly 100, or are short peaks all right? What does the refused user get? **Begin** with a token bucket for a single user: a struct with `mu`, `tokens`, `last`, and a method `Allow() bool` that works out how many tokens have been added since `last`. No goroutine and no ticker needed! Then a map from user to bucket with a mutex of its own. **Say on your own:** the map grows without limit, so throw out buckets that haven't been used for a while. Test with synctest, so that a second costs nothing. **At the end:** with several servers it needs a shared place such as Redis, or 100 divided by the number of servers as an approximation. And that in real life you'd take `golang.org/x/time/rate`, which does exactly this. That last sentence is often the one that's remembered.
:::
