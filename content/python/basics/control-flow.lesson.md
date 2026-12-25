---
title: Decide, repeat, stop
level: beginner
minutes: 10
summary: "if, for and while are quickly learned. The art is in loops that read like a sentence, and in leaving a function early instead of nesting ever deeper."
outcomes:
  - Write conditions without unnecessary comparisons
  - Loop over things and not over numbers
  - Know when while is the right choice
  - Take apart data with match
key_points:
  - Loop over the things themselves. If you need the number, use enumerate.
  - zip walks through two lists side by side. With strict=True it reports unequal lengths.
  - Empty things count as False. But 0 does too, and that's sometimes wrong.
  - Return early rather than nesting deeply.
  - Never change a list while you're looping over it.
references:
  - {kind: docs, title: "More Control Flow Tools", url: "https://docs.python.org/3/tutorial/controlflow.html", source: Python, minutes: 20, why: "The official tutorial, with all forms of match."}
  - {kind: docs, title: "PEP 636: Structural Pattern Matching Tutorial", url: "https://peps.python.org/pep-0636/", source: Python, minutes: 15, why: "Explains match on a small text adventure. Reads well."}
  - {kind: article, title: "Loop Like a Native", url: "https://nedbatchelder.com/text/iter.html", source: Ned Batchelder, minutes: 20, why: "Shows step by step how clumsy loops become clear ones."}
interview:
  - q: What does the else on a for loop do?
    level: intermediate
    a: "It runs if the loop ended without a break. I read it as nobreak. It's useful for searching, if I've found something I break, and in the else I handle not found. As many people don't know it, I often prefer a function with return, or next with a default value."
  - q: Why shouldn't you delete from a list while looping over it?
    level: beginner
    a: "The loop remembers a position. If I delete the current element, everything moves up by one, and the next step skips one. With a dict I even get a RuntimeError. I build a new list with the ones I want to keep, or loop over a copy."
---
A traffic policeman at a crossing. An ambulance is coming? Let it through. Otherwise: is the light green? Let them go. Otherwise: stop. They go through the possibilities **in order, and take the first that fits.**

```python
def signal(ambulance, green):
    if ambulance:
        return "go"
    elif green:
        return "go"
    else:
        return "stop"
```

That's `if`. The order matters: if `green` came first, nothing would go wrong here, but as soon as the ambulance should do something different, it would.

## What counts as true?

You don't have to write `if len(items) > 0`. Empty things count as False:

:::compare
title: True or false?
tabs:
  - label: Counts as False
    text: |
      `None`, `False`, `0`, `0.0`, `""`, `[]`, `{}`, `set()`

      In short: nothing, zero and empty.
  - label: Counts as True
    text: |
      Everything else. `"0"` too, and `"False"`, and `[0]`. They're not empty.
  - label: The trap
    text: |
      ```python
      def price_text(price=None):
          if not price:                 # wrong for 0
              return "unknown"
          return f"₹{price}"
      ```
      A free item (0) becomes "unknown". If you mean "not given", write `if price is None`.
:::

## Loop over things, not numbers

A bank clerk with a stack of cheques doesn't say "cheque number 0, cheque number 1 …". They take **the next cheque**.

```python
names = ["Asha", "Ravi", "Meena"]

for i in range(len(names)):       # clumsy
    print(names[i])

for name in names:                # like the clerk
    print(name)
```

If you need the number too, or two lists together:

```python
for i, name in enumerate(names, start=1):
    print(i, name)

ages = [31, 27, 45]
for name, age in zip(names, ages, strict=True):
    print(name, age)
```

:::slides
title: What enumerate and zip hand you
frames:
  - title: "enumerate"
    text: "On every pass a pair: number and thing."
    viz:
      - {type: table, rows: ["1st pass", "2nd pass", "3rd pass"], cols: ["i", "name"], cells: [[1, Asha], [2, Ravi], [3, Meena]]}
  - title: "zip"
    text: "Like a zip fastener: one tooth from the left, one from the right."
    viz:
      - {type: table, rows: ["1st pass", "2nd pass", "3rd pass"], cols: ["name", "age"], cells: [[Asha, 31], [Ravi, 27], [Meena, 45]]}
  - title: "Without strict, the longer one is cut off"
    text: "If an age is missing, Meena disappears **silently**. With `strict=True` you get a ValueError. That's almost always better."
    viz:
      - {type: table, rows: ["1st pass", "2nd pass", "missing"], cols: ["name", "age"], cells: [[Asha, 31], [Ravi, 27], [Meena, "–"]], tones: {"2,0": bad, "2,1": bad}}
:::

:::quiz
questions:
  - q: "`for x in items: if x < 0: items.remove(x)` with [-1, -2, 3]. What's left?"
    options: ["[3]", "[]", "[-2, 3]: after removing -1, everything moves up, and -2 is skipped", "Error"]
    answer: 3
    why: "Better: `items = [x for x in items if x >= 0]`. Build a new one instead of cutting up the old one while walking on it."
  - q: "What does `for i in range(2, 10, 3)` run through?"
    options: ["2, 5, 8", "2, 5, 8, 11", "3, 6, 9", "2 to 10"]
    answer: 1
    why: "Start included, end excluded, steps of 3."
:::

## while: until something happens

`for` when you know **over what**. `while` when you only know **until when**: until the user says "stop", until the answer's good enough, until the page is the last one.

```python
def collect_pages(fetch):
    page, out = 1, []
    while True:
        items = fetch(page)
        if not items:
            break
        out.extend(items)
        page += 1
    return out
```

`while True` with a `break` in the middle is quite normal in Python. But make sure there really is a way out. With things from outside, a maximum number of attempts belongs in it too.

## Get out early

Compare:

:::compare
title: The same thing, twice
tabs:
  - label: Nested
    text: |
      ```python
      def ship(order):
          if order:
              if order["paid"]:
                  if order["address"]:
                      return "shipped"
                  else:
                      return "no address"
              else:
                  return "not paid"
          else:
              return "no order"
      ```
      What you want is in the middle, three levels deep.
  - label: Out early
    text: |
      ```python
      def ship(order):
          if not order:
              return "no order"
          if not order["paid"]:
              return "not paid"
          if not order["address"]:
              return "no address"
          return "shipped"
      ```
      First everything that doesn't work. The normal case stands at the end, not indented.
:::

The second version is longer by no line at all, and you can read it from top to bottom without remembering anything.

## match: by shape

Events arrive as dicts, in different shapes. Instead of a chain of `if … and "x" in event and …`:

```python
def describe(event):
    match event:
        case {"type": "click", "x": x, "y": y}:
            return f"click at {x},{y}"
        case {"type": "key", "key": "Escape" | "q"}:
            return "quit"
        case {"type": "key", "key": key}:
            return f"key {key}"
        case _:
            return "unknown"
```

`match` checks the **shape** and at the same time takes out the values. `x` and `y` are new names, not comparisons! For a simple comparison with three values, a dict or `if` is enough.

:::sort
prompt: What do you take?
buckets: [for, while, match]
items:
  - {text: "Greet every customer in the list", into: for, why: "You know over what."}
  - {text: "Ask until the input is valid", into: while, why: "Nobody knows how often."}
  - {text: "Messages of different shapes, each handled differently", into: match, why: "Check the shape and take out the values."}
  - {text: "Read a file line by line", into: for, why: "`for line in f` works directly."}
:::

:::video
youtube_id: EnSu9hHGq5o
title: "Loop like a native: while, for, iterators, generators"
channel: Next Day Video
minutes: 29
why: "Ned Batchelder's talk. After it you'll hardly ever write range(len(…)) again."
:::

:::think
prompt: |
  Find the first customer older than 60 in a list of dicts, or `None`. Write it once with `for` and `break`, once with `return`, and once in a single line with `next`. Which do you like best?
answer: |
  ```python
  people = [{"name": "Asha", "age": 31}, {"name": "Om", "age": 64}]

  # 1. break: needs a variable beforehand
  found = None
  for p in people:
      if p["age"] > 60:
          found = p
          break

  # 2. return: a function of its own
  def first_senior(people):
      for p in people:
          if p["age"] > 60:
              return p
      return None

  # 3. next with a default value
  found = next((p for p in people if p["age"] > 60), None)
  ```

  The third is short and stops at the first hit, exactly like the others. Without the `None` at the end, it would raise `StopIteration` if nobody's found.

  In everyday life, the second is often best: the function has a **name** that says what it does, and you can test it. As soon as the condition gets longer, the one-liner becomes a puzzle.
:::
