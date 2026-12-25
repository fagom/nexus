---
title: Slices and maps
level: beginner
minutes: 13
summary: A slice is a window onto an array, not the array itself. Whoever understands this one picture avoids the most famous bugs in Go.
outcomes:
  - Explain length, capacity and append with a drawing
  - Recognise when two slices share the same data
  - Use maps safely
key_points:
  - A slice consists of a pointer, a length and a capacity.
  - append may write into the old array or create a new one. So always use the result.
  - Two slices can share an array. Copy if you want to keep something.
  - A map has no order, and it mustn't be written to by several goroutines at once.
references:
  - {kind: article, title: "Go Slices: usage and internals", url: "https://go.dev/blog/slices-intro", source: The Go blog, minutes: 9, why: "The official drawing of it."}
  - {kind: article, title: "Arrays, slices (and strings): The mechanics of 'append'", url: "https://go.dev/blog/slices", source: Rob Pike, minutes: 24, why: "Builds append step by step. Worth every minute."}
  - {kind: article, title: Go maps in action, url: "https://go.dev/blog/maps", source: The Go blog, minutes: 7, why: "Everything on maps, on one page."}
  - {kind: video, title: "Unveiling Slices in Go: What They Are and How They Work", url: "https://www.youtube.com/watch?v=aXl8AvawPoU", source: Code & Learn, minutes: 10, why: "The window in motion."}
interview:
  - q: What does append do when the capacity is used up?
    level: intermediate
    a: It creates a new, larger array, copies everything over and returns a slice onto it. Small ones are roughly doubled, and beyond a few hundred elements they grow by less, tending towards a quarter. The old array stays as it was, so other slices onto it no longer see any changes. That's why you always write s = append(s, x).
  - q: Is a map in Go safe for several goroutines?
    level: intermediate
    a: Only for reading. As soon as one writes, all the accesses need a lock. The runtime often detects simultaneous access and ends the program with a fatal error, which can't be caught. I'd take a map with a mutex, and sync.Map only for special cases, such as keys that are written once and then read often.
---
A long shelf with teas, and you show somebody a section of it through a cardboard frame: "From here to here." If you move the frame, no tea is moved. And if you take away a tin, it's gone from **everybody's** frame.

The shelf is the **array**. The frame is the **slice**.

## Three numbers

A slice is tiny: a **pointer** to the first element, a **length** and a **capacity** (how far the shelf goes on after the start).

```go
a := []int{1, 2, 3, 4}
b := a[:2]             // the first two
fmt.Println(len(b), cap(b))   // 2 4
```

Nothing was copied. Now it gets interesting:

:::slides
title: The most famous surprise in Go
frames:
  - title: Two frames, one shelf
    text: "a shows all four, and b only the first two. But b's capacity is 4, so there's room for more behind it."
    viz:
      - type: table
        title: The shared array
        cols: ["0", "1", "2", "3"]
        cells: [[1, 2, 3, 4]]
        tones: {"0,0": blue, "0,1": blue}
  - title: b = append(b, 99)
    text: "There's room, so append writes **into the existing array**. The 3 is gone. a is now [1 2 99 4], though nobody touched a."
    viz:
      - type: table
        title: The shared array
        cols: ["0", "1", "2", "3"]
        cells: [[1, 2, 99, 4]]
        tones: {"0,0": blue, "0,1": blue, "0,2": bad}
  - title: With a limit
    text: "c := a[:2:2]. The third number limits the capacity to 2. append(c, 7) finds no room, creates a new array and copies. a stays unharmed."
    viz:
      - type: table
        title: "a's array"
        cols: ["0", "1", "2", "3"]
        cells: [[1, 2, 99, 4]]
      - type: table
        title: "c's own array"
        cols: ["0", "1", "2"]
        cells: [[1, 2, 7]]
        tones: {"0,2": found}
:::

So the rules are:

1. **Always write `s = append(s, x)`.** You don't know whether it's still the same array.
2. **If you pass a slice on or store it**, and want to change it afterwards, copy it first: `slices.Clone(s)`.
3. A function that gets a slice can change its **elements**, but not your length.

## Growing

If an array's full, append takes a larger one. In my run, the capacities were 4, 8, 16, 32, 64, 128, 256, 512, 848, 1280, 1792, and so on. First doubling, then more cautiously. If you know the size beforehand, say so:

```go
ids := make([]int, 0, len(users))    // length 0, room for all of them
```

:::bars
title: Appending 10,000 numbers
unit: " µs"
caption: "Without the hint there were 19 allocations and 358 KB, and with it, one and 82 KB."
items:
  - {label: "var s []int", value: 41}
  - {label: "make([]int, 0, 10000)", value: 23}
:::

A popular typo: `make([]int, 10)` and then append. That gives you ten zeros at the front, and your values after them.

:::note
kind: warning
title: A small frame holds a large shelf
text: |
  Read a file of 100 MB, and keep only `data[:16]`. As long as this tiny slice lives, the **whole** array stays in memory. The solution is a copy: `bytes.Clone(data[:16])`.
:::

## The slices package

Hardly anyone writes these loops by hand any more:

```go
slices.Contains(teas, "Assam")
slices.Sort(prices)
slices.SortFunc(teas, func(a, b Tea) int { return cmp.Compare(a.Price, b.Price) })
slices.Max(prices)
teas = slices.DeleteFunc(teas, func(t Tea) bool { return t.SoldOut })
```

## Maps

```go
stock := map[string]int{"Assam": 12, "Sencha": 0}

n := stock["Oolong"]          // 0, no error
n, ok := stock["Oolong"]      // 0, false. Now you know the difference
delete(stock, "Assam")        // fine even if it isn't there
stock["Sencha"]++             // works for new keys too
```

:::cards
title: What you should know about maps
items:
  - {front: "Without order", back: "range gives a **different** order each time, on purpose, so that nobody relies on it. Sort the keys: slices.Sorted(maps.Keys(m))."}
  - {front: "Keys must be comparable", back: "Numbers, texts, structs made of those. Slices aren't. A struct as a key is very handy: map[Point]bool."}
  - {front: "A set", back: "map[string]bool, or map[string]struct{} if you want to save the last byte."}
  - {front: "Not for several at once", back: "If one goroutine writes while another reads, the program ends with \"concurrent map read and map write\". That can't be caught."}
:::

:::sort
prompt: Is that safe?
buckets: [Safe, A bug]
items:
  - {text: "for _, x := range nilSlice {}", into: Safe, why: "Zero passes."}
  - {text: "append(s, x) without using the result", into: A bug, why: "The compiler even refuses to build it."}
  - {text: "delete(m, k) while going over m with range", into: Safe, why: "Explicitly allowed in Go."}
  - {text: "Two goroutines that both write to m", into: A bug, why: "Fatal error. Put a mutex around it."}
  - {text: "Test: expects the keys of a map in a certain order", into: A bug, why: "Sometimes green, sometimes red."}
:::

:::quiz
questions:
  - q: "a := []int{1,2,3}; b := a[:1]; b = append(b, 9). What's a?"
    options: ["[1 2 3]", "[1 9 3]", "[1 2 3 9]", "[1 9]"]
    answer: 2
    why: b has a capacity of 3, so append writes into the shared array, at position 1.
  - q: "How do you tell whether a key is really in a map?"
    options: ["v, ok := m[k]", "if m[k] != nil", "len(m[k])", "try and catch"]
    answer: 1
    why: Without ok, a missing key gives the zero value, which could also be a genuine entry.
  - q: "s := make([]int, 5); s = append(s, 1). What's len(s)?"
    options: ["1", "5", "6", "10"]
    answer: 3
    why: Five zeros are already in there. Probably make([]int, 0, 5) was meant.
:::

:::video
youtube_id: aXl8AvawPoU
title: "Unveiling Slices in Go | What They Are and How They Work"
channel: Code & Learn
minutes: 10
why: "Pointer, length and capacity, drawn and with code."
:::

:::think
prompt: |
  A function returns all the combinations of letters. It appends to `path`, and at the end of each branch does `result = append(result, path)`. The number of results is right, but many are the same, and wrong. Why?
answer: |
  All the entries in `result` are frames on the **same array**. After `path` has been stored, the search goes back, and writes other letters into the same places. Thus everything already stored changes too. Whether it happens even depends on whether append happened to create a new array, and so it works for short inputs and not for longer ones, which makes it particularly nasty. The solution is a copy when storing: `result = append(result, slices.Clone(path))`. This is by far the most common Go bug in interview tasks with backtracking.
:::
