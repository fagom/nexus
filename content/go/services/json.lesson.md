---
title: JSON without surprises
level: intermediate
minutes: 11
summary: From struct to JSON and back is one line. What happens with missing fields, wrong names and large numbers is where bugs come from, and why there's a version 2.
outcomes:
  - Control the format with struct tags
  - Distinguish missing, null and zero
  - Know what json/v2 does differently
key_points:
  - Only exported fields, so with a capital letter, are taken into account.
  - v1 is lenient, with spelling, duplicates and unknown fields. That hides mistakes.
  - Use a pointer if "not given" matters.
  - Go 1.27 brought encoding/json/v2, stricter and quicker.
references:
  - {kind: article, title: JSON and Go, url: "https://go.dev/blog/json", source: The Go blog, minutes: 7, why: "The basics, still valid."}
  - {kind: docs, title: encoding/json/v2, url: "https://pkg.go.dev/encoding/json/v2", source: The Go team, minutes: 51, why: "The new package. The beginning lists all the differences from v1."}
  - {kind: video, title: "json/v2 is fixing many of Go's JSON quirks", url: "https://www.youtube.com/watch?v=8fcjcoXXMVQ", source: Dreams of Code, minutes: 18, why: "Each quirk with an example. Recorded when it was still an experiment."}
  - {kind: video, title: "Go 1.27 JSON v2: What Actually Changed?", url: "https://www.youtube.com/watch?v=ivxEJNPBn4I", source: Abah Joseph, minutes: 8, why: "The finished state, briefly."}
interview:
  - q: How do you distinguish in a PATCH request whether a field is missing or was set to zero?
    level: intermediate
    a: With pointers. A *int is nil if the field was missing, and otherwise points to the value, 0 included. If null has to have a third meaning, such as delete, a pointer isn't enough. Then I take a small generic type with a flag that notes in UnmarshalJSON whether the field was there at all.
  - q: Why might an ID get broken in JSON?
    level: intermediate
    a: If it's decoded into any, a number becomes a float64, and that's exact only up to 2 to the power of 53. Larger IDs are rounded. JavaScript has the same problem. Decode into a struct with int64, or send large IDs as strings, which is safest for all sides.
---
A form that somebody fills in by hand. A good clerk asks: "It says 'Nmae' here, do you mean your name?" A tired one stamps it, and the field stays empty.

Go's old JSON package is the tired clerk. The new one asks.

## There and back

```go
type Tea struct {
	Name   string    `json:"name"`
	Price  int       `json:"price"`
	Tags   []string  `json:"tags"`
	Note   string    `json:"note,omitempty"`     // leave out if empty
	SoldAt time.Time `json:"sold_at,omitzero"`   // leave out if zero
	secret string                                // lowercase: is never in it
}

b, err := json.Marshal(tea)
err = json.Unmarshal(b, &tea)
```

In quotation marks after the field is the **tag**. Without it, the field would be called `Name` with a capital letter.

:::cards
title: Small print
items:
  - {front: "A nil slice", back: "v1 makes `null` of it, and many a JavaScript frontend crashes on `null.map`. v2 makes `[]`."}
  - {front: "omitempty and time", back: "Has no effect with time.Time in v1, as a struct is never \"empty\". That's why omitzero has existed since 1.24."}
  - {front: "json:\"-\"", back: "Never include. For password hashes."}
  - {front: "Lowercase fields", back: "Are ignored, without an error. A popular reason for \"why's my JSON empty?\""}
:::

## What v1 lets through

I gave both versions the same inputs:

:::slides
title: The same typing error, two clerks
frames:
  - title: Wrong capitals
    text: "{\"NAME\": \"a\"}. v1 thinks: must mean name. v2 regards it as unknown, and the field stays empty."
    viz:
      - type: table
        cols: [input, v1, v2]
        cells: [["NAME", "accepted", "ignored"]]
        tones: {"0,1": amber, "0,2": blue}
  - title: The same name twice
    text: "{\"name\":\"a\", \"name\":\"b\"}. v1 takes the last. v2 reports \"duplicate object member name\". This was a genuine security problem, if a check in front takes the first one and your service the last."
    viz:
      - type: table
        cols: [input, v1, v2]
        cells: [["NAME", "accepted", "ignored"], ["twice", "last wins", "error"]]
        tones: {"1,1": bad, "1,2": found}
  - title: Unknown field
    text: "{\"nmae\": \"a\"}. Both ignore it by default. With v1: dec.DisallowUnknownFields(). With v2: json.RejectUnknownMembers(true)."
    viz:
      - type: table
        cols: [input, v1, v2]
        cells: [["NAME", "accepted", "ignored"], ["twice", "last wins", "error"], ["nmae", "ignored", "ignored"]]
        tones: {"2,1": amber, "2,2": amber}
  - title: Wrong type
    text: "{\"name\": 5}. Both refuse, and say which field it is."
    viz:
      - type: table
        cols: [input, v1, v2]
        cells: [["NAME", "accepted", "ignored"], ["twice", "last wins", "error"], ["nmae", "ignored", "ignored"], ["5", "error", "error"]]
        tones: {"3,1": found, "3,2": found}
:::

Should you refuse unknown fields? For your **own** API, usually yes: a caller with a typo finds out at once. For answers from **others**: no. They may add fields without your service failing.

## Missing, null or zero?

```go
type PatchTea struct {
	Name  *string `json:"name"`
	Price *int    `json:"price"`
}
```

| Input | `Price` |
|---|---|
| `{}` | `nil`: don't touch |
| `{"price": 0}` | points to 0: free from now on |
| `{"price": null}` | `nil`: like missing |

If `null` has to mean "delete", you need a small type of your own that remembers whether the field came up at all.

:::note
kind: warning
title: Large numbers
text: |
  If you decode into `any` or `map[string]any`, every number becomes a `float64`. I tried `12345678901234567`, and out came `1.2345678901234568e+16`. The last digit's wrong. A struct with `int64` keeps it. The browser has the same limit, and so large IDs are best sent as **strings**.
:::

## A format of its own

If a type has the method `MarshalJSON` or `MarshalText`, that's what gets used. Handy for a status that's a number inside and should be a word outside:

```go
func (s Status) MarshalText() ([]byte, error) {
	switch s {
	case StatusOpen:
		return []byte("open"), nil
	case StatusPaid:
		return []byte("paid"), nil
	}
	return nil, fmt.Errorf("unknown status %d", s)
}
```

`MarshalText` works for keys of maps and in logs as well.

## Large amounts

`json.Marshal` builds everything in memory. For a list of 100,000 orders, write piece by piece into the answer instead: `json.NewEncoder(w).Encode(order)` per line. This format is called **NDJSON** or JSON Lines: one JSON per line. The receiver can begin with the first one before the last has been written.

## Switching to v2?

In 1.27, v1 already runs on the new foundation, with the old behaviour, so existing programs change nothing. For new code, take `encoding/json/v2` straight away. For existing code, v2 has options with which you bring back individual old habits, and so you can move one step at a time.

:::sort
prompt: What do you take?
buckets: [Struct with values, Struct with pointers, "map[string]any"]
items:
  - {text: "Create an order, all fields required", into: Struct with values, why: "Afterwards check whether they make sense."}
  - {text: "Change individual fields of a profile", into: Struct with pointers, why: "nil means: leave it alone."}
  - {text: "Pass on a webhook with unknown content", into: "map[string]any", why: "Or better still jsontext.Value, or json.RawMessage in v1, which leaves the bytes untouched."}
:::

:::quiz
questions:
  - q: "A struct has a field `price int`. What's in the JSON?"
    options: ["Nothing of it", "price", "Price", "An error"]
    answer: 1
    why: Lowercase fields aren't visible to the json package. It has to be Price, with a tag json:"price".
  - q: "Your answer contains \"tags\": null, and the frontend crashes. The simplest repair with v1?"
    options: ["omitempty", "A pointer to the slice", "Create the slice as empty and not nil, tags = []string{}", "any instead of []string"]
    answer: 3
    why: An empty, non-nil slice becomes []. With v2 that's the default.
  - q: "Should you refuse unknown fields in answers from somebody else's API?"
    options: ["Yes, always", "Yes, with v2", "Only in tests", "No, or a new field at their end breaks your service"]
    answer: 4
    why: Be strict with what you're sent as orders, and lenient with additions from others.
:::

:::video
youtube_id: 8fcjcoXXMVQ
title: "json/v2 is fixing many of Go's JSON quirks"
channel: Dreams of Code
minutes: 18
why: "The background to why a package that works got a second version."
:::

:::think
prompt: |
  Service A in Go sends `{"user_id": 9007199254740993}`. Service B in Node reads it, and sends the ID back. Afterwards A can't find the user. What's happened, and what do you change so that no client has to be adapted at once?
answer: |
  9007199254740993 is 2 to the power of 53, plus 1. JavaScript stores numbers as `float64`, and so it becomes ...992. A doesn't know that one, or worse still, it's **another** user. The right thing would be to send the ID as a string (`json:"user_id,string"` in Go). But changing it breaks everyone who expects a number. So a transition: send **both**, `user_id` and in addition `user_id_str`, just as Twitter once did, and accept both when reading. Then the clients move over one by one, and you watch in the metrics when the old field is no longer used. For new APIs: IDs are strings from the beginning. You never do arithmetic with them anyway.
:::
