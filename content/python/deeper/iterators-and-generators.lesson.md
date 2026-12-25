---
title: Only the next one, please
level: intermediate
minutes: 11
summary: "A 40 GB file on a laptop with 8 GB? No problem if you only ever ask for the next line. Generators make functions that pause, and pipelines in which nothing piles up."
outcomes:
  - Explain what a for loop really does
  - Write generators with yield
  - Process large data with constant memory
  - Avoid the trap of the empty generator
key_points:
  - An iterator only knows how to give you the next one.
  - yield pauses the function and remembers everything.
  - Nothing runs until somebody asks. So errors come later too.
  - Walked through once, then empty.
references:
  - {kind: docs, title: "itertools", url: "https://docs.python.org/3/library/itertools.html", source: Python, minutes: 20, why: "The toolbox. The recipes at the end are a good read."}
  - {kind: docs, title: "Functional Programming HOWTO", url: "https://docs.python.org/3/howto/functional.html", source: Python, minutes: 25, why: "Iterators and generators from the ground up, in one go."}
  - {kind: article, title: "Loop Like a Native", url: "https://nedbatchelder.com/text/iter.html", source: Ned Batchelder, minutes: 20, why: "Second half, how generators separate the how from the what of a loop."}
interview:
  - q: What's the difference between an iterable and an iterator?
    level: intermediate
    a: "An iterable can give me an iterator, with iter(). A list is one, and every for loop gets a fresh iterator from it, so I can go through it as often as I like. An iterator has a position and gives the next element with next(), until StopIteration. It's used up after that. A generator is an iterator. That's why a second loop over it finds nothing."
  - q: When does a generator not help?
    level: intermediate
    a: "When something needs everything at once, sorting, a median, the length, or going through several times. sorted(gen) pulls everything into memory anyway. For small amounts a list is simpler and easier to debug, since you can look at it. And if the generator holds a file open and the consumer stops halfway, I have to think about who closes it."
---
In a government office stands a machine with token numbers. You press, out comes 41. Then 42. Then 43. It never shows you "all the numbers". It can do exactly one thing: **give the next one.**

That's an iterator.

```python
it = iter(["tea", "rice"])
next(it)       # 'tea'
next(it)       # 'rice'
next(it)       # StopIteration
```

And a `for` loop does nothing else. It calls `iter()`, then `next()` again and again, and stops at `StopIteration`. That's why you can loop over lists, dicts, files and much more: they can all give the next one.

## A function that pauses

```python
def tokens(start):
    n = start
    while True:
        yield n
        n += 1

t = tokens(41)
next(t)        # 41
next(t)        # 42
```

`while True`, and yet it doesn't hang. `yield` hands something out and **pauses the function**. It remembers where it was and what's in its variables. At the next `next()`, it goes on in the line after it.

:::slides
title: Pause and go on
nodes:
  you: user 0,1.2 You
  gen: worker 5,1.2 tokens(41)
  n: note 5,3.6 n = 41
frames:
  - title: "t = tokens(41)"
    text: "**Nothing's running yet.** You only get a generator that's ready."
    links: ["you ..> gen: created"]
  - title: "next(t)"
    text: "Now it runs up to yield, hands out 41 and pauses."
    links: ["you ~> gen: next", "gen -> n"]
    hot: [gen]
  - title: "next(t) again"
    text: "It wakes up after the yield, counts up, comes to yield again: 42."
    links: ["gen ~> you: 42", "gen -> n"]
    hot: [n]
:::

:::quiz
questions:
  - q: "You call `tokens(\"x\")`. When does the error come (\"x\" + 1)?"
    options: ["At the second next(), since only then is counted up", "Right away", "Never", "On import"]
    answer: 1
    why: "Generators are lazy, with errors too. If you want to check inputs at once, put the check in a normal function that then returns the generator."
  - q: "`g = (x*x for x in range(3)); print(list(g)); print(list(g))`. What's printed second?"
    options: ["[0, 1, 4]", "Error", "None", "[]"]
    answer: 4
    why: "Used up. No error, no warning. The most common surprise with generators."
:::

## An assembly line rather than warehouses

A log of 40 GB. You want the slowest requests to `/pay`.

:::compare
title: Two ways through the file
tabs:
  - label: Warehouses
    text: |
      ```python
      lines = open("log").readlines()          # 40 GB in memory
      rows = [parse(l) for l in lines]         # again
      pay = [r for r in rows if r[0] == "/pay"]
      ```
      Every station waits until the previous one's completely finished, and puts everything in a warehouse.
  - label: Assembly line
    text: |
      ```python
      def parse(lines):
          for line in lines:
              path, ms = line.split()
              yield path, int(ms)

      def only(rows, wanted):
          for path, ms in rows:
              if path == wanted:
                  yield ms

      with open("log") as f:
          print(max(only(parse(f), "/pay")))
      ```
      **One** line goes through all the stations. Then the next. In memory: one line.
:::

:::slides
title: Who's pulling?
nodes:
  f: doc 0,1 File
  p: worker 3.4,1 parse
  o: worker 6.8,1 only
  m: panel 10.2,1 max
frames:
  - title: "The question goes to the left"
    text: "max asks only for the next one. only asks parse. parse asks the file. **The end pulls, nobody pushes.**"
    links: ["m ~> o: next?", "o ~> p: next?", "p ~> f: next?"]
  - title: "One line comes to the right"
    text: "It runs through everything before the second is even read."
    links: ["f ~> p: line", "p ~> o: row", "o ~> m: 412"]
    hot: [m]
:::

And each station is a small function with a name that you can test alone, with a list instead of a file.

## Passing on: yield from

A tree of folders, arbitrarily deep:

```python
def walk(tree):
    for name, content in tree.items():
        if isinstance(content, dict):
            yield from walk(content)
        else:
            yield name

list(walk({"a": 1, "docs": {"b": 2, "old": {"c": 3}}}))     # ['a', 'b', 'c']
```

`yield from` means: pass on everything that one hands out.

## The toolbox

:::cards
title: From itertools
items:
  - {front: "`islice(gen, 10)`", back: "The first ten. The only way to cut something off an endless generator."}
  - {front: "`batched(rows, 500)`", back: "In packages of 500. Ideal for storing in a database (from Python 3.12)."}
  - {front: "`chain(a, b)`", back: "One after another as if they were one."}
  - {front: "`groupby(rows, key)`", back: "Neighbours with the same key together. **Only neighbours!** So sort beforehand."}
  - {front: "`pairwise(xs)`", back: "(1,2), (2,3), (3,4). For differences between neighbours."}
:::

```python
from itertools import batched, islice

list(islice(tokens(1), 3))                 # [1, 2, 3]
[list(b) for b in batched(range(5), 2)]    # [[0, 1], [2, 3], [4]]
```

## When not

:::sort
prompt: Generator or list?
buckets: [Generator, List]
items:
  - {text: "Go through a file with 200 million lines once", into: Generator, why: "It doesn't fit in memory."}
  - {text: "Seven days of the week", into: List, why: "Small, needed often, easy to look at."}
  - {text: "Fetch pages from an API until enough hits have been found", into: Generator, why: "If the consumer stops, no further page is fetched."}
  - {text: "Values you need for the mean **and** the spread", into: List, why: "Twice through. A generator would be empty the second time."}
:::

:::note
kind: warning
title: "with inside a generator"
text: "If a generator opens a file with `with` and the consumer stops halfway, the file stays open until the generator is cleaned up. It's clearer to open the file outside and pass it in, as above."
:::

:::video
youtube_id: bD05uGo_sVI
title: "Python Tutorial: Generators - How to use them and the benefits you receive"
channel: Corey Schafer
minutes: 11
why: "Ends with a measurement of time and memory: list against generator."
:::

:::think
prompt: |
  An API delivers customers page by page: `fetch(page)` returns a list, empty after the last page. Write a generator `all_customers(fetch)` so that the user simply writes `for c in all_customers(fetch)`. What does the caller no longer have to know? And what happens if they stop after the third?
answer: |
  ```python
  def all_customers(fetch):
      page = 1
      while items := fetch(page):
          yield from items
          page += 1
  ```

  The caller no longer knows that there are **pages** at all. If the API switches to cursors tomorrow, only this function changes.

  If they stop after the third customer, page 2 is never fetched. With a function that returns a list, all 400 pages would first be loaded.

  That's the real strength of generators: they separate "**how do I get at it**" from "**what do I do with it**", without all of it having to be in memory.

  Something to consider: between two `next()`, a lot of time may pass, because the caller's working in between. In the meantime, page numbers may shift if new customers are added, and you'd see someone twice or not at all. That's a property of page numbers, not of generators. Cursors help against it.
:::
