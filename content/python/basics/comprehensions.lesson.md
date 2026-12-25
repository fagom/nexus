---
title: A new pile from an old one
level: beginner
minutes: 9
summary: "Take each, change it, put it on a new pile. This pattern occurs in every programme, and Python has a line for it that reads like a sentence. As long as you stop in time."
outcomes:
  - Read and write comprehensions fluently
  - Tell filter and case distinction apart
  - Save memory with generators
  - Notice when a loop would be clearer
key_points:
  - "[what for each in where if condition]. In this order."
  - A filter if stands at the back, an if with else at the front.
  - With round brackets it's calculated one by one, on demand.
  - A comprehension builds something. If only the side effect matters, use for.
  - If you have to read it twice, write it as a loop.
references:
  - {kind: docs, title: "List Comprehensions", url: "https://docs.python.org/3/tutorial/datastructures.html", source: Python, minutes: 10, why: "Section 5.1.3 onwards, including nested ones."}
  - {kind: article, title: "Python List Comprehensions: Explained Visually", url: "https://treyhunner.com/2015/12/python-list-comprehensions-now-in-color/", source: Trey Hunner, minutes: 10, why: "Colours show which part of the loop goes where. The method from this lesson."}
  - {kind: docs, title: "Functional Programming HOWTO", url: "https://docs.python.org/3/howto/functional.html", source: Python, minutes: 25, why: "Section on generator expressions."}
interview:
  - q: List comprehension or generator expression?
    level: intermediate
    a: "If I need the result several times, want an index or its length, a list. If I only pass it on once, for instance to sum, any or max, a generator. It holds one element at a time instead of all, and any can stop at the first hit. For small amounts, there's no noticeable difference in speed, a list is sometimes even faster."
  - q: Is a comprehension faster than a loop with append?
    level: intermediate
    a: "Somewhat, since the append lookup and call are saved, often some ten to thirty percent. But that's not the reason to use it. The reason is that you can see at once that a new list is being built and nothing else happens. If it were really about speed for numbers, I'd take NumPy, that's a different order of magnitude."
---
A shop. The owner says: "For every price tag in this pile, write a new one with 20% on top, and put the new ones on a fresh pile."

Take each, transform, onto a new pile. As a loop:

```python
prices = [100, 40, 250]
new = []
for p in prices:
    new.append(p * 1.2)
```

Four lines, of which only one is interesting (`p * 1.2`). So Python lets you write only what matters:

```python
new = [p * 1.2 for p in prices]
```

Read aloud: "**p times 1.2, for each p in prices.**"

## The parts move

You can turn every such loop into a comprehension by moving three parts. Nothing's invented:

:::slides
title: From the loop to the line
frames:
  - title: "The loop"
    text: "Three parts: **where from**, **which**, **what**."
    viz:
      - {type: table, rows: ["for p in prices", "if p > 50", "append(p * 1.2)"], cols: ["part"], cells: [["where from"], ["which"], ["what"]], tones: {"0,0": blue, "1,0": amber, "2,0": violet}}
  - title: "The comprehension"
    text: "**What** moves to the front. The rest stays in the same order."
    viz:
      - {type: array, title: "[ … ]", values: ["p * 1.2", "for p in prices", "if p > 50"], tones: {0: violet, 1: blue, 2: amber}}
  - title: "With values"
    text: "40 is filtered out."
    viz:
      - {type: array, title: prices, values: [100, 40, 250], tones: {1: dim}}
      - {type: array, title: new, values: ["120.0", "300.0"]}
:::

## Two different ifs

This confuses everyone once:

:::compare
title: Where does the if go?
tabs:
  - label: At the back = filter
    text: |
      ```python
      [p for p in prices if p > 50]        # [100, 250]
      ```
      Decides **whether** something goes on the pile. The new pile can be smaller.
  - label: At the front = choice
    text: |
      ```python
      ["dear" if p > 50 else "cheap" for p in prices]
      # ['dear', 'cheap', 'dear']
      ```
      Decides **what** goes on the pile. An `else` is compulsory. The pile stays the same size.
:::

:::quiz
questions:
  - q: "`[x for x in data if x else 0]`. What happens?"
    options: ["Filters", "Syntax error: an else belongs at the front", "Replaces with 0", "Returns None"]
    answer: 2
    why: "At the back there's only a filter without else. Meant was `[x if x else 0 for x in data]`."
  - q: "`[print(x) for x in items]`. Why does nobody like this?"
    options: ["It doesn't work", "It's slower", "print can't do that", "It builds a list full of None that nobody needs. For side effects there's for"]
    answer: 4
    why: "Whoever reads a comprehension expects a result. If only something's to **happen**, say so with a loop."
:::

## The same with other brackets

```python
words = ["tea", "rice", "tea", "dal"]

{w: len(w) for w in words}        # dict: {'tea': 3, 'rice': 4, 'dal': 3}
{len(w) for w in words}           # set:  {3, 4}
(len(w) for w in words)           # generator: nothing calculated yet
```

A few useful everyday lines:

```python
users = [{"id": 1, "name": "Asha"}, {"id": 2, "name": "Om"}]
by_id = {u["id"]: u for u in users}               # an index for looking up
codes = {"IN": "India", "NP": "Nepal"}
{v: k for k, v in codes.items()}                  # turned round
```

## Round brackets: only when somebody asks

`[…]` builds everything at once. `(…)` hands over **one at a time**, on demand.

:::diagram
title: The whole pile, or one by one
nodes:
  src: dataset 0,1.6 10 million rows
  lst: db 4,0 "[ … ]" | all in memory
  gen: worker 4,3.2 "( … )" | one at a time
  sum: note 8,1.6 sum()
links: ["src -> lst: everything", "lst -> sum", "src ..> gen: on demand", "gen -> sum"]
hot: [gen]
caption: "The sum's the same. Only the left way needs space for ten million numbers."
:::

```python
total = sum(p * 1.2 for p in prices)           # no extra brackets needed
any(p > 200 for p in prices)                   # stops at the first hit
```

:::note
kind: warning
title: Only once
text: "A generator can be walked through once. After that it's empty, without an error message. If a second `sum` gives 0, that's the reason."
:::

## When to stop

Nested loops work, in the same order as in the loop:

```python
rows = [[1, 2], [3, 4]]
[x for row in rows for x in row]          # [1, 2, 3, 4]
```

But look at this:

```python
[f(x) if x.ok else g(x) for y in ys if y.active for x in y.items if x.kind in KINDS]
```

It's correct. Nobody wants to look for a bug in it. A rule of thumb: **one** loop, **one** condition. If there's more, write a loop, or give the parts names.

:::sort
prompt: Comprehension or loop?
buckets: [Comprehension, Loop]
items:
  - {text: "All emails in lower case", into: Comprehension, why: "Take each, transform. Made for this."}
  - {text: "Send an email to each", into: Loop, why: "Nothing's being built."}
  - {text: "Read rows, skip faulty ones with try/except and log them", into: Loop, why: "try doesn't fit in a comprehension, and logging is a side effect."}
  - {text: "Set of all cities in the orders", into: Comprehension, why: "`{o.city for o in orders}`"}
  - {text: "Running sum", into: Loop, why: "Every step needs the previous one. Or `itertools.accumulate`."}
:::

:::order
prompt: "How do you write a longer one without errors?"
items:
  - "First where from, so `for x in items`"
  - "Then which, so `if …`"
  - "At the end what, and put it at the front"
  - "Read aloud. If you stumble, make a loop of it"
why: "You think from left to right, but the most important thing depends on what x is. So write it in the order in which it's calculated."
:::

:::video
youtube_id: 3dt4OGnU5sM
title: "Python Tutorial: Comprehensions - How they work and why you should be using them"
channel: Corey Schafer
minutes: 18
why: "Always puts the loop and the comprehension next to each other."
:::

:::think
prompt: |
  From `orders = [{"city": "Pune", "total": 300}, {"city": "Goa", "total": 50}, {"city": "Pune", "total": 200}]` you want the sum per city. Try it as a dict comprehension. What's not so nice about it, and what would you take instead?
answer: |
  It works:

  ```python
  {c: sum(o["total"] for o in orders if o["city"] == c)
   for c in {o["city"] for o in orders}}
  ```

  But for **each** city, it goes through all the orders again. With 500 cities and 100,000 orders, that's 50 million steps. And you have to read it twice.

  A loop needs one pass and is clearer:

  ```python
  from collections import defaultdict

  totals = defaultdict(int)
  for o in orders:
      totals[o["city"]] += o["total"]
  ```

  Whenever something is **accumulated** across several elements, the comprehension is the wrong tool. It considers each element on its own.

  (With a table of a million rows you'd write `df.groupby("city")["total"].sum()`. That comes in the pandas part.)
:::
