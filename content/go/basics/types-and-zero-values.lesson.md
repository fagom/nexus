---
title: Types and useful zeros
level: beginner
minutes: 11
summary: In Go, no variable is ever undefined. Each begins with a sensible zero, and good types are built so that this zero already works.
outcomes:
  - Name the zero value of every type
  - Convert between numbers, texts and bytes safely
  - Distinguish "zero" from "not given"
key_points:
  - Everything has a zero value, 0, "", false or nil.
  - Go never converts by itself. You write int64(n).
  - len of a string counts bytes and not characters.
  - A type of your own costs nothing and prevents mix-ups.
references:
  - {kind: article, title: "Strings, bytes, runes and characters in Go", url: "https://go.dev/blog/strings", source: Rob Pike, minutes: 11, why: "Clears up once and for all what's in a string."}
  - {kind: course, title: A Tour of Go, url: "https://go.dev/tour/", source: The Go team, why: "The chapter \"Basics\", with exercises."}
  - {kind: docs, title: Go FAQ, url: "https://go.dev/doc/faq", source: The Go team, why: "Look for the questions on types and conversions. The reasons are interesting."}
interview:
  - q: What are zero values, and why are they useful?
    level: beginner
    a: Every variable without an initial value gets its type's zero, so 0, an empty string, false or nil. There's no undefined memory. Good types make use of it. A sync.Mutex or a bytes.Buffer can be used immediately, without a constructor.
  - q: Why does len("Grüße") return 7?
    level: intermediate
    a: A string is a sequence of bytes, normally UTF-8. ü and ß take two bytes each. For characters you count runes, with utf8.RuneCountInString, and range over a string goes through runes too. Even a rune isn't always what a person regards as one character, for example with a family emoji.
---
A new notebook. In some languages, whatever the previous owner scribbled is still in it. In others there's a note: "undefined, please don't read". In Go it's **empty**, and empty is a perfectly good state.

## Zero is always something

```go
var count int          // 0
var name string        // ""
var ready bool         // false
var teas []string      // nil, and yet len(teas) is 0
var tea *Tea           // nil
```

:::cards
title: Good types already work at zero
items:
  - {front: "var mu sync.Mutex", back: "Unlocked, ready to use."}
  - {front: "var buf bytes.Buffer", back: "Empty. Write into it straight away."}
  - {front: "var teas []string", back: "nil, but append(teas, \"Assam\") works. So does range."}
  - {front: "var m map[string]int", back: "The exception! Reading gives 0, and writing **crashes**: assignment to entry in nil map. You need make(map[string]int)."}
:::

That's worth remembering for your own types: arrange things so that zero is a good starting point. `Timeout: 0` might mean "the usual limit", for example.

## Numbers never convert by themselves

```go
var qty int = 3
var price float64 = 4.5
total := qty * price             // doesn't build: mismatched types
total := float64(qty) * price    // 13.5
```

Laborious? Yes. But nothing gets rounded in secret. A few results that surprise people:

```go
7 / 2        // 3, integer division
-7 / 2       // -3, towards zero
7.0 / 2      // 3.5
```

Usually you take `int` (64 bits on today's computers) and `float64`. For money: `int` with cents, and not `float64`. That applies in every language.

## Text consists of bytes

:::slides
title: "What's in \"Grüße\"?"
frames:
  - title: Seven bytes
    text: "len(\"Grüße\") is 7. ü and ß each need two bytes in UTF-8."
    viz:
      - type: table
        cols: ["0", "1", "2", "3", "4", "5", "6"]
        cells: [["47", "72", "c3", "bc", "c3", "9f", "65"]]
        tones: {"0,2": amber, "0,3": amber, "0,4": violet, "0,5": violet}
  - title: Five runes
    text: "A **rune** is a character in Unicode, so a number. []rune(\"Grüße\") has 5 of them."
    viz:
      - type: table
        cols: ["0", "1", "2", "3", "4"]
        cells: [[G, r, ü, ß, e]]
        tones: {"0,2": amber, "0,3": violet}
  - title: range jumps along
    text: "for i, r := range s gives you runes, and i is the position of the **byte**. So with \"né!\" it's 0, 1 and 3."
    viz:
      - type: table
        cols: [i, r]
        cells: [[0, n], [1, é], [3, "!"]]
        tones: {"2,0": amber}
  - title: A trap
    text: "s[2] gives a **byte**, half an ü. Anyone who shortens a text with s[:3] can cut a character in two."
    viz:
      - type: table
        cols: ["s[:3]"]
        cells: [["47 72 c3"]]
        tones: {"0,0": bad}
:::

Strings can't be changed. Whoever assembles one from many parts with `+=` copies everything each time. Measured, with 1,000 pieces:

:::bars
title: Joining 1,000 small texts together
unit: " µs"
caption: "With += there are 999 allocations and 530 KB copied. A strings.Builder needs 9."
items:
  - {label: "s += \"x\"", value: 65.5}
  - {label: strings.Builder, value: 2.3}
:::

## Types of your own

```go
type UserID string
type TeaID string

func Order(user UserID, tea TeaID) { ... }

Order(teaID, userID)   // doesn't build
```

At run time it's still a plain string. But mixed-up arguments, one of the most common mistakes of all, are found by the compiler. You already know a good example: `time.Duration`. `time.Sleep(5 * time.Second)` says what's meant.

For a fixed choice you use constants. `iota` counts up:

```go
type Status int

const (
	StatusUnknown Status = iota   // 0
	StatusOpen                    // 1
	StatusPaid                    // 2
)
```

Always leave zero for "unknown". Otherwise a forgotten value is by accident a valid one.

## Zero, or not given?

A price of `0`: is it free, or did nobody enter it? The zero value can't distinguish the two. When it matters, use a **pointer**. `nil` means "not given":

```go
type Update struct {
	Price *int
}

u := Update{Price: new(450)}   // since 1.26, new takes a value
```

:::sort
prompt: Does zero suffice, or do you need a pointer?
buckets: [Zero suffices, Pointer]
items:
  - {text: "A counter of visits", into: Zero suffices, why: "0 means none yet, and that's correct."}
  - {text: "PATCH: change the price only if one was sent", into: Pointer, why: "0 is a possible price. nil means leave it alone."}
  - {text: "An optional note, where empty and missing mean the same", into: Zero suffices, why: "Don't distinguish what makes no difference."}
  - {text: "A temperature that a sensor may not have supplied", into: Pointer, why: "0 degrees is a real temperature."}
:::

:::quiz
questions:
  - q: "var m map[string]int. What happens with m[\"tea\"] = 1?"
    options: ["It works", "The compiler refuses", "The program crashes, since the map is nil", "Nothing"]
    answer: 3
    why: Reading from a nil map is allowed, writing isn't. Create it with make.
  - q: "What does len(\"né!\") return?"
    options: ["4", "3", "2", "5"]
    answer: 1
    why: é takes two bytes, so 1 + 2 + 1.
  - q: "Why should the first constant in a status be \"unknown\"?"
    options: ["It's faster", "iota demands it", "For the alphabetical order", "So that a forgotten value doesn't look like a valid status"]
    answer: 4
    why: Zero is what's in there if nobody has set anything.
:::

:::read
title: "Strings, bytes, runes and characters in Go"
url: https://go.dev/blog/strings
source: Rob Pike
minutes: 11
why: "By one of the people who invented UTF-8 as well."
:::

:::think
prompt: |
  A function should shorten a text to 20 characters for a preview. Your colleague writes `return s[:20]`. Name three things that can go wrong.
answer: |
  First: if the text is **shorter** than 20 bytes, the program crashes (`slice bounds out of range`). Second: 20 **bytes** aren't 20 characters. The cut may go through the middle of an ü, and afterwards there's a broken character in the preview. Third: even with runes, `[]rune(s)[:20]`, you can cut up something that a person sees as a single character, such as an emoji with a skin tone or a letter with a combined accent. For a preview, runes are usually good enough: go through with `range`, count, and cut at the position `i` that you reach. That also saves copying the whole text.
:::
