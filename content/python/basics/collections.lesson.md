---
title: Four containers, four strengths
level: beginner
minutes: 11
summary: "List, dict, set and tuple can often replace each other, until the data gets large. Then the choice decides between a blink and a coffee break. This is about choosing by what you ask."
outcomes:
  - Choose the right container from the question
  - Estimate which operations are slow
  - Use Counter, defaultdict and deque
key_points:
  - List for order, dict for looking up, set for "is it in there?", tuple for things that belong together.
  - "`x in list` looks at everything. `x in set` goes straight there."
  - Only fixed things can be keys.
  - Counter, defaultdict and deque save you most of the bookkeeping.
references:
  - {kind: docs, title: "Data Structures", url: "https://docs.python.org/3/tutorial/datastructures.html", source: Python, minutes: 20, why: "All methods with examples."}
  - {kind: docs, title: "collections", url: "https://docs.python.org/3/library/collections.html", source: Python, minutes: 15, why: "Counter, defaultdict, deque. The recipes at the end of each section are worth it."}
  - {kind: article, title: "TimeComplexity", url: "https://wiki.python.org/moin/TimeComplexity", source: Python Wiki, minutes: 5, why: "One table with the cost of every operation. Bookmark it."}
interview:
  - q: Why is a lookup in a dict fast, and what can be a key?
    level: beginner
    a: "From the key, a hash is calculated, a number that says directly where to look. So on average it doesn't depend on the size. For that, the hash must never change, so only immutable things work as keys, strings, numbers, tuples of such. A list as a key gives a TypeError. If I need several values as a key, I take a tuple."
  - q: When do you use a deque rather than a list?
    level: intermediate
    a: "When I add or remove at the front. With a list, pop(0) moves everything, so O(n). With a deque both ends are O(1). So for queues, breadth-first search, and with maxlen for the last N entries. In return, access in the middle is slow with a deque."
---
In the gym, a row of numbered lockers. Number 57? You go straight there. In a phone directory you look up a **name**, not a number. At the door of a wedding, someone has a guest list: is the person on it or not? And a pair of shoes belongs together and always stays a pair.

Those are the four:

:::compare
title: Four containers
tabs:
  - label: list
    text: |
      `["tea", "rice", "tea"]`

      **Order, with a number.** Duplicates allowed. Append at the back, sort, go through.
  - label: dict
    text: |
      `{"tea": 40, "rice": 90}`

      **Look up by key.** Each key once. Keeps the order in which things were inserted.
  - label: set
    text: |
      `{"tea", "rice"}`

      **Is it in there?** No duplicates, no order. And calculating with sets.
  - label: tuple
    text: |
      `("Pune", 18.52, 73.86)`

      **Belongs together, stays like that.** Each place has its own meaning. Can be a key.
:::

## The question decides

Two lists, 50,000 emails each. Which are in both?

```python
common = [e for e in a if e in b]            # b is a list
```

For each of the 50,000, `in b` goes through the list, on average halfway. That's over a **billion** comparisons. Now with one extra line:

```python
b_set = set(b)
common = [e for e in a if e in b_set]
```

:::bars
title: 50,000 × "is it in there?", for emails that aren't
unit: ms
caption: "An example, measured on one laptop. Your numbers will differ, the order of magnitude won't."
items:
  - {label: "in list", value: 17600}
  - {label: "in set", value: 2}
:::

:::slides
title: Why is a set so fast?
frames:
  - title: "In a list: ask everyone"
    text: "Is it you? Is it you? Is it you? …"
    viz:
      - {type: array, values: [ravi, asha, om, meena, tara], tones: {0: dim, 1: dim, 2: dim, 3: active}, pointers: {looking: 3}}
  - title: "In a set: calculate where to look"
    text: "From \"meena\" a number is calculated, and that's the compartment. **One look.**"
    viz:
      - {type: map, title: "compartments", entries: [["2", ravi], ["5", meena], ["6", asha], ["11", tara], ["12", om]], tones: {"5": found}}
:::

This trick is called hashing. For it, a key must never change, or it'd be in the wrong compartment. So lists can't be keys, tuples can.

:::quiz
questions:
  - q: "You're to remember which (row, column) cells have been visited. What do you take?"
    options: ["A list of lists", "A dict of lists", "A set of tuples: `visited.add((r, c))`", "A string"]
    answer: 3
    why: "The question is \"have I been here?\". The pair must be fixed, so a tuple."
  - q: "`d[\"x\"]` or `d.get(\"x\")`?"
    options: ["Always get", "Always []", "There's no difference", "[] if the key must exist (KeyError tells you about a mistake), get if it may be missing"]
    answer: 4
    why: "Whoever writes get everywhere turns a clear error into a None that causes trouble three functions later."
:::

## Calculating with sets

```python
paid = {"asha", "ravi", "om"}
invited = {"asha", "meena", "om"}

paid & invited       # both:      {'asha', 'om'}
invited - paid       # not paid:  {'meena'}
paid | invited       # all
paid ^ invited       # only in one
```

Each of these would otherwise be a loop. And you can read from the line what was meant.

## The box of specialists

Most of the bookkeeping has been done for you already, in `collections`:

```python
from collections import Counter, defaultdict, deque

Counter("mississippi").most_common(2)      # [('i', 4), ('s', 4)]

by_city = defaultdict(list)                # missing key? an empty list
for name, city in [("Asha", "Pune"), ("Om", "Delhi"), ("Tara", "Pune")]:
    by_city[city].append(name)
# {'Pune': ['Asha', 'Tara'], 'Delhi': ['Om']}

last = deque(maxlen=3)                     # only ever the last three
for x in range(5):
    last.append(x)
# deque([2, 3, 4], maxlen=3)
```

:::note
kind: warning
title: defaultdict creates things when you look
text: "`if by_city[\"Goa\"]:` creates an entry for Goa. If you only want to check, use `\"Goa\" in by_city`."
:::

## A list isn't a queue

`append` and `pop()` at the back are quick. At the **front**, `insert(0, x)` and `pop(0)` have to move everything. With 100,000 waiting ones, that hurts. `deque` has `appendleft` and `popleft`, both immediately.

:::sort
prompt: What do you take?
buckets: [list, dict, set, deque]
items:
  - {text: "Prices per item number", into: dict, why: "Look up."}
  - {text: "Search history in the order of the inputs", into: list, why: "Order, duplicates allowed."}
  - {text: "Which users were online today (each once)", into: set, why: "No duplicates, \"is X in it?\""}
  - {text: "Print jobs, whoever comes first is first", into: deque, why: "In at the back, out at the front."}
  - {text: "Banned words, checked for every message", into: set, why: "Many questions of \"is it in there?\""}
:::

:::note
kind: tip
title: Names instead of places
text: "If you write `row[3]` and have to think about what the 3 was, a tuple is no longer the right thing. Take a dataclass. That's in the lesson after next."
:::

:::video
youtube_id: W8KRzm-HUcc
title: "Python Tutorial for Beginners 4: Lists, Tuples, and Sets"
channel: Corey Schafer
minutes: 29
why: "All the important methods, demonstrated one after another."
:::

:::think
prompt: |
  From a log with a million lines (`"asha /home"`, `"om /cart"` …) you want to know: the ten most visited pages, and how many **different** people visited each page. Which containers do you take? Write it in one pass.
answer: |
  ```python
  from collections import Counter, defaultdict

  def summary(lines):
      visits = Counter()
      people = defaultdict(set)
      for line in lines:
          user, page = line.split()
          visits[page] += 1
          people[page].add(user)
      return [(page, n, len(people[page])) for page, n in visits.most_common(10)]
  ```

  - **Counter** for "how often", with `most_common` ready-made.
  - **defaultdict(set)** for "how many different": the set throws away the duplicates by itself.

  Each line costs a constant amount, so a million lines take about a second.

  `lines` may be an open file: `with open("log.txt") as f: summary(f)`. Then it's read line by line, and only the counts are in memory.

  What gets big are the sets: with a million different people and 1,000 pages, potentially a lot. If "about 1.2 million" is enough, there are estimating counters like HyperLogLog that manage with 12 KB per page.
:::
