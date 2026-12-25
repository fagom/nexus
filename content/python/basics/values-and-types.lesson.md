---
title: Names are labels, not boxes
level: beginner
minutes: 10
summary: "Two variables, one list, and suddenly something changes that you never touched. Once you picture names as labels on lockers, a whole class of Python bugs stops being mysterious."
outcomes:
  - Explain what `=` really does
  - Predict when a change shows up in two places
  - Tell changeable types from fixed ones
  - Choose between == and is
key_points:
  - A name is a label on an object. Assigning moves the label and copies nothing.
  - Lists, dicts and sets can change. Numbers, strings and tuples can't.
  - Two names on one list see each other's changes.
  - "== asks whether two things are equal, `is` whether they're the same thing."
  - Never use a list as a default value for a parameter.
references:
  - {kind: article, title: "Facts and myths about Python names and values", url: "https://nedbatchelder.com/text/names.html", source: Ned Batchelder, minutes: 15, why: "The best explanation of this topic, full of small drawings."}
  - {kind: docs, title: "Python Tutor", url: "https://pythontutor.com/", source: Python Tutor, minutes: 10, why: "Paste in code and watch the labels move, line by line."}
  - {kind: docs, title: "Data model", url: "https://docs.python.org/3/reference/datamodel.html", source: Python, minutes: 20, why: "The precise version. The first section on objects, values and types is enough."}
interview:
  - q: Does Python pass arguments by value or by reference?
    level: beginner
    a: "Neither fits exactly. The function gets another name for the same object. If it changes the object, for example with append, the caller sees that. If it assigns a new value to its name, only its own label moves, and the caller notices nothing. So whether something is changed outside depends on whether I mutate or assign."
  - q: What's wrong with `def add(x, items=[])`?
    level: intermediate
    a: "The default is created once, when the function is defined, and then shared by every call. So the list grows from call to call. I use None as the default and create the list inside. The same trap exists with a dict, and with something like datetime.now() as a default, which would be frozen at the time of the import."
---
A row of lockers in a school. Every locker holds something. On the doors there are stickers with names. **The sticker isn't the content.** It only helps you find the locker.

That's how variables work in Python. In `x = [1, 2]`, two things happen: a list is created somewhere, and the label `x` is stuck on it.

## Copying? No, a second sticker

```python
x = [1, 2]
y = x
y.append(3)
print(x)        # [1, 2, 3]
```

You never touched `x`, and yet it has changed. Why?

:::slides
title: "What does y = x do?"
frames:
  - title: "x = [1, 2]"
    text: "One list, one label."
    viz:
      - {type: map, title: names, entries: [[x, "locker A"]], tones: {x: blue}}
      - {type: array, title: "locker A", values: [1, 2]}
  - title: "y = x"
    text: "**A second label on the same locker.** Nothing was copied."
    viz:
      - {type: map, title: names, entries: [[x, "locker A"], [y, "locker A"]], tones: {x: blue, y: amber}}
      - {type: array, title: "locker A", values: [1, 2]}
  - title: "y.append(3)"
    text: "y goes to the locker and puts something in. Whoever looks in through x sees it."
    viz:
      - {type: map, title: names, entries: [[x, "locker A"], [y, "locker A"]], tones: {x: blue, y: amber}}
      - {type: array, title: "locker A", values: [1, 2, 3], tones: {2: active}}
  - title: "y = [9]"
    text: "Now the label **moves** to another locker. x stays where it was."
    viz:
      - {type: map, title: names, entries: [[x, "locker A"], [y, "locker B"]], tones: {x: blue, y: amber}}
      - {type: array, title: "locker A", values: [1, 2, 3]}
      - {type: array, title: "locker B", values: [9]}
:::

So there are two kinds of action, and they look alike:

- **Assign** (`y = …`): moves a label. Never affects anyone else.
- **Change** (`y.append(…)`, `y[0] = …`, `y.name = …`): changes the content. Everyone with a label on it sees it.

If you really want a copy: `y = x.copy()` or `y = list(x)`.

## What can change, and what can't

:::compare
title: Two families
tabs:
  - label: Changeable
    text: |
      `list`, `dict`, `set`, and most objects of your own classes.

      They have methods that change **themselves**: `append`, `update`, `add`. These return `None`. So `x = x.sort()` is a classic: afterwards x is `None`.
  - label: Fixed
    text: |
      `int`, `float`, `bool`, `str`, `tuple`, `frozenset`, `None`.

      Every operation returns a **new** object. `name.upper()` doesn't change name. You have to write `name = name.upper()`.
:::

With fixed objects, it doesn't matter how many labels hang on them, since nobody can change them. The whole trouble only exists with changeable ones.

:::quiz
questions:
  - q: "`a = 5; b = a; b += 1`. What's a?"
    options: ["6", "Error", "5", "None"]
    answer: 3
    why: "A number can't change. `b += 1` creates the 6 and moves the label b there. a still hangs on the 5."
  - q: "`a = [1]; b = a; b += [2]`. What's a?"
    options: ["[1]", "[2]", "Error", "[1, 2]"]
    answer: 4
    why: "With lists, `+=` changes the existing one. `b = b + [2]`, on the other hand, would create a new one. One of the few places where the two aren't the same."
:::

## Equal or the same?

Two people have each bought the same book. The books are **equal**. But they aren't **the same** book.

```python
a = [1, 2]
b = [1, 2]
a == b      # True:  equal content
a is b      # False: two lockers
```

Almost always you want `==`. There's one place for `is`: `if x is None`. There's only one single `None`, so the question makes sense there.

:::note
kind: warning
title: "\"But it worked with is\""
text: "`x is 5` may happen to be True, because Python keeps small numbers and some strings ready and reuses them. With larger ones, it suddenly isn't any more. Python itself warns about such lines by now."
:::

## The famous trap

```python
def add(item, basket=[]):       # don't do this
    basket.append(item)
    return basket

print(add("tea"))               # ['tea']
print(add("rice"))              # ['tea', 'rice']  ?!
```

The default list is created **once**, when Python reads the `def`. Every call without a basket gets the same one. The right way:

```python
def add(item, basket=None):
    if basket is None:
        basket = []
    basket.append(item)
    return basket
```

:::sort
prompt: Does the caller notice the change afterwards?
buckets: ["Yes", "No"]
items:
  - {text: "The function does `items.append(1)`", into: "Yes", why: "Changes the content of the shared locker."}
  - {text: "The function does `items = []`", into: "No", why: "Only moves its own label."}
  - {text: "The function does `name = name.strip()`", into: "No", why: "A string can't change, and the assignment only concerns the inside."}
  - {text: "The function does `user[\"age\"] = 30`", into: "Yes", why: "Changes the dict."}
:::

## Copies with a false bottom

`copy()` copies only the outer layer. Whatever's inside is shared:

```python
rows = [[1, 2], [3, 4]]
other = rows.copy()
other[0].append(99)
print(rows)                     # [[1, 2, 99], [3, 4]]
```

If you need everything new: `copy.deepcopy(rows)`. Usually it's better not to change things that somebody else is also holding, and to build something new instead.

:::video
youtube_id: 8EOdCDy_fcs
title: "What is a Variable in Python? Mutable vs Immutable"
channel: Joseph Loves Python
minutes: 13
why: "Names, objects and what changes when you assign, shown step by step."
:::

:::think
prompt: |
  You want a 3 × 3 board full of zeros: `board = [[0] * 3] * 3`. Then `board[0][0] = 1`. What does the board look like now, and why? How do you do it right?
answer: |
  ```text
  [[1, 0, 0], [1, 0, 0], [1, 0, 0]]
  ```

  `[...] * 3` doesn't create three rows but **three labels on the same row**. If you change one, all three change.

  With the inner `[0] * 3`, the same thing happens, but there it does no harm: numbers can't change, and `row[0] = 1` moves only one label within the row.

  Right:

  ```python
  board = [[0] * 3 for _ in range(3)]
  ```

  Here `[0] * 3` is executed anew on every pass, so there are three different rows.

  Whenever something changes in "too many places", ask: **how many objects do I really have here?** `id(board[0]) == id(board[1])` or `board[0] is board[1]` tells you immediately.
:::
