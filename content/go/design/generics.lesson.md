---
title: Generics, in moderation
level: intermediate
minutes: 12
summary: Write a function once for many types, checked by the compiler. Since 1.27 it's possible for methods too. The art lies in knowing when you don't need it.
outcomes:
  - Write generic functions and types with constraints
  - Decide between generics, an interface and simply writing it twice
  - Use iterators with range
key_points:
  - Type parameters are for containers and for functions over any elements.
  - If it's about behaviour, take an interface. If it's about types, generics.
  - The constraint says what you may do with the type.
  - Start with concrete code. Make it generic the third time.
references:
  - {kind: article, title: When To Use Generics, url: "https://go.dev/blog/when-generics", source: Ian Lance Taylor, minutes: 9, why: "The guideline by the person who helped to build them. Short and clear."}
  - {kind: docs, title: "Tutorial: Getting started with generics", url: "https://go.dev/doc/tutorial/generics", source: The Go team, minutes: 11, why: "To join in, from two duplicated functions to one."}
  - {kind: video, title: "GopherCon 2021: Generics!", url: "https://www.youtube.com/watch?v=Pa_e9EeCdy8", source: Robert Griesemer and Ian Lance Taylor, minutes: 29, why: "Type parameters, constraints and type inference, from the designers."}
interview:
  - q: When do you use generics and when an interface?
    level: intermediate
    a: An interface if I want to call methods and don't care which type is behind it, such as io.Reader. Generics if the same code works for several types and the type should be kept, for instance a function that takes a slice of T and returns a T. If the bodies of the functions differ, neither of them, but several functions.
  - q: What does ~int mean in a constraint?
    level: advanced
    a: All types whose underlying type is int, so also a type UserID int of your own. Without the tilde, only int itself would be allowed. In the standard library that's in cmp.Ordered, so that slices.Sort works with your own types as well.
---
A moving box. You write "books" on it, or "crockery". The box doesn't change, but nobody puts books in the crockery box.

Before generics, Go had two possibilities: build a separate box for each content, or one with "anything" on it, and look inside every time you take something out.

## Your first one

```go
func Map[T, U any](in []T, f func(T) U) []U {
	out := make([]U, 0, len(in))
	for _, v := range in {
		out = append(out, f(v))
	}
	return out
}

names := Map(teas, func(t Tea) string { return t.Name })   // []string
```

In the square brackets are the **type parameters**. When you call it, Go works out by itself that `T` is `Tea` and `U` is `string`. The result is really a `[]string`, and not something you'd have to convert first.

## What may you do with T?

With `any`: nearly nothing. Store it, pass it on. Not even compare. That's what the **constraint** is for:

:::cards
title: The most important constraints
items:
  - {front: "any", back: "Anything at all. You can only pass it about."}
  - {front: "comparable", back: "== and != work. Needed for keys of a map."}
  - {front: "cmp.Ordered", back: "< and > work too: numbers and texts."}
  - {front: "Your own", back: "interface { ~int | ~float64 }. A list of permitted types. The ~ includes types built on them."}
  - {front: "With a method", back: "interface { comparable; ID() string }. Both can be combined."}
:::

```go
func Max[T cmp.Ordered](first T, rest ...T) T {
	for _, v := range rest {
		if v > first {
			first = v
		}
	}
	return first
}
Max(3, 9, 4)      // 9
Max("a", "b")     // b
```

(In real life you'd take the built-in `max`, or `slices.Max`.)

## Generic types

The best use: containers.

```go
type Stack[T any] struct{ items []T }

func (s *Stack[T]) Push(v T) { s.items = append(s.items, v) }

func (s *Stack[T]) Pop() (T, bool) {
	var zero T
	if len(s.items) == 0 {
		return zero, false
	}
	v := s.items[len(s.items)-1]
	s.items = s.items[:len(s.items)-1]
	return v, true
}

var s Stack[string]
s.Push(42)        // doesn't build
```

`var zero T` is the usual trick for "nothing", because you don't know which zero fits.

Since **1.27**, methods may have **type parameters of their own**. For years you had to write a free function for that. One restriction remains: methods in interfaces can't be generic.

## Which tool?

:::slides
title: Three questions
nodes:
  q: user 0,1.6 Same code?
  t: doc 6,0 Write it twice
  i: gateway 6,3.2 Only its methods?
  f: service 12,1.6 Interface
  g: worker 12,4.8 Generics
frames:
  - title: Is the body really the same?
    text: "If the functions only look similar, but do different things for each type, write several. Clear and boring."
    links: ["q ~> t: no"]
    hot: [t]
  - title: Is it only about calling methods?
    text: "\"Give me something that can Read.\" Then an interface is the simpler solution, and `func f(r io.Reader)` reads better than `func f[T io.Reader](r T)`."
    links: ["q ~> i: yes", "i ~> f: yes"]
    hot: [f]
  - title: Should the type be kept?
    text: "In goes a []Tea, and out comes a Tea and not an any. Or a container that only accepts one kind. That's what generics are for."
    links: ["q -> i", "i ~> g: no"]
    hot: [g]
:::

:::sort
prompt: What do you take?
buckets: [Generics, Interface, Neither]
items:
  - {text: "A cache with keys and values of any type", into: Generics, why: "A container. The type should be kept."}
  - {text: "A function that sends notifications by email or SMS", into: Interface, why: "Different behaviour behind the same method."}
  - {text: "Removing duplicates from a slice", into: Generics, why: "The same code for all comparable types."}
  - {text: "Two functions for two types, each with its own special cases", into: Neither, why: "The commonality is only on the surface."}
  - {text: "Saving users and orders in the database, with different SQL", into: Neither, why: "Two functions. A generic Repository[T] promises a similarity that isn't there."}
:::

:::note
kind: tip
title: The third time
text: |
  Write it for one type. If you need it for a second, copy it. If a third comes along, you know what they really have in common, and then you make it generic. Whoever begins with the general case guesses, and usually guesses wrong.
:::

## range over functions

Since 1.23 you can use `range` with a function of your own. That fits well with generics:

```go
func Pages(ctx context.Context, api *Client) iter.Seq2[Order, error] {
	return func(yield func(Order, error) bool) {
		for cursor := ""; ; {
			page, err := api.List(ctx, cursor)
			if err != nil {
				yield(Order{}, err)
				return
			}
			for _, o := range page.Orders {
				if !yield(o, nil) {
					return          // the caller said break
				}
			}
			if cursor = page.Next; cursor == "" {
				return
			}
		}
	}
}

for order, err := range Pages(ctx, api) { ... }
```

The caller sees a simple loop, and knows nothing about pages. If they stop after three, no more are fetched. The standard library uses this everywhere: `maps.Keys(m)` is an iterator, and `slices.Sorted(maps.Keys(m))` makes a sorted slice of it.

:::quiz
questions:
  - q: "Which constraint do you need for `a == b`?"
    options: ["any", "comparable", "error", "None"]
    answer: 2
    why: any would also allow slices, and they can't be compared.
  - q: "`func Print[T fmt.Stringer](v T) { fmt.Println(v.String()) }`. What's simpler?"
    options: ["With any instead of T", "With reflection", "Nothing, that's ideal", "func Print(v fmt.Stringer)"]
    answer: 4
    why: It only calls a method, and the type isn't kept. That's precisely the job of an interface.
  - q: "What does yield return if the caller has broken off the loop?"
    options: ["false", "true", "An error", "Nothing, it panics"]
    answer: 1
    why: Then your function has to end at once. If it calls yield again, it panics.
:::

:::read
title: When To Use Generics
url: https://go.dev/blog/when-generics
source: Ian Lance Taylor
minutes: 9
why: "The rule in one sentence: if you're writing the same code several times and only the types differ, consider it."
:::

:::think
prompt: |
  Somebody in the team has built `Filter`, `Map` and `Reduce`, and now writes: `Reduce(Map(Filter(orders, isPaid), total), 0, add)`. What do you say in the review?
answer: |
  It works, and people from JavaScript will like it. In Go, though, it's usually harder to read than this:

  ```go
  sum := 0
  for _, o := range orders {
      if o.Paid {
          sum += o.Total
      }
  }
  ```

  The loop goes through the list **once**, creates no slices in between, errors can be dealt with in it, and everybody in the team understands it at once. The chain creates two temporary slices, and has to be read from the inside out. A `Map` on its own is sometimes nice, for taking the names out of a list. I'd say so in a friendly way, and not forbid it, but suggest the simplest thing that the next person understands at once. That's what counts in Go as style.
:::
