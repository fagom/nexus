---
title: A crate instead of a hundred bags
level: beginner
minutes: 11
summary: "A hundred tiffin boxes, each in its own bag, or all in one crate. That's the difference between a list and an array, and the reason why NumPy calculates twenty times faster."
outcomes:
  - Create arrays and read their shape
  - Choose parts with slices, masks and index lists
  - Calculate without loops
  - Avoid the trap with views
key_points:
  - One type, one block of memory, one shape.
  - Calculate with the whole array, not with each element.
  - A mask is an array of True and False, and it chooses.
  - A slice is a window onto the same data. A mask makes a copy.
references:
  - {kind: docs, title: "NumPy: the absolute basics for beginners", url: "https://numpy.org/doc/stable/user/absolute_beginners.html", source: NumPy, minutes: 30, why: "The official entry, with many small pictures."}
  - {kind: article, title: "A Visual Intro to NumPy", url: "https://jalammar.github.io/visual-numpy/", source: Jay Alammar, minutes: 15, why: "All operations drawn as coloured boxes. Ideal if you think in pictures."}
  - {kind: docs, title: "Copies and views", url: "https://numpy.org/doc/stable/user/basics.copies.html", source: NumPy, minutes: 6, why: "When you get a window and when a copy."}
  - {kind: course, title: "Python Data Science Handbook", url: "https://jakevdp.github.io/PythonDataScienceHandbook/", source: Jake VanderPlas, minutes: 60, why: "Chapter 2 is about NumPy. The whole book is free to read."}
interview:
  - q: Why is NumPy faster than a Python loop?
    level: beginner
    a: "In a list there are pointers to objects spread over the memory, and for every element Python checks the type, looks up the operation and creates a new object. In an array the bare numbers lie next to each other, the type is checked once, and then a compiled loop runs that uses the processor's caches and vector instructions. If I loop over an array in Python, I lose all of this, and it's even slower than with a list."
  - q: When do you get a view, when a copy?
    level: intermediate
    a: "Slices with start, stop and step and also reshape and T usually return a view, the same memory with a different window. Boolean masks and index lists return a copy. This matters if I change something, or if a small slice keeps a huge array alive. With np.shares_memory I can check, and with copy I make it explicit."
---
You have 100 steel tiffin boxes. Either each is in its own cloth bag, the bags all over the room. To put on a lid, you go to every bag. Or all are **in one crate**, side by side. One instruction, "lids on", and a machine does it in one go.

The bags are a Python list. The crate is a NumPy array.

```python
import numpy as np

a = np.array([[1, 2, 3],
              [4, 5, 6]])
a.shape        # (2, 3)
a.dtype        # dtype('int64')
```

The price for this is that you can't throw anything into the crate that you like. For it to work, two things are fixed: all have **the same type** (`dtype`), and the crate has a **shape** (`shape`). Two rows, three columns.

:::bars
title: Sum of squares of a million numbers
unit: ms
caption: "Measured once on one laptop (rounded). Yours will give different numbers and a similar ratio."
items:
  - {label: "Python loop over a list", value: 22}
  - {label: "(x * x).sum()", value: 1}
:::

## Calculating with everything at once

```python
prices = np.array([100.0, 40.0, 250.0])
prices * 1.2                       # array([120.,  48., 300.])
prices - prices.mean()             # array([-30., -90., 120.])
prices > 50                        # array([ True, False,  True])
```

No loop. You write what's to happen with the crate, not with the individual box.

**Along which axis?** With tables you have to say in which direction to sum:

:::slides
title: axis is the direction that disappears
frames:
  - title: "a.sum()"
    text: "Everything together: 21."
    viz:
      - {type: grid, title: "a", cells: [[1, 2, 3], [4, 5, 6]], tones: {"0,0": active, "0,1": active, "0,2": active, "1,0": active, "1,1": active, "1,2": active}}
  - title: "a.sum(axis=0)"
    text: "The **rows** (axis 0) disappear. One sum per column: [5, 7, 9]."
    viz:
      - {type: grid, title: "a", cells: [[1, 2, 3], [4, 5, 6]], tones: {"0,0": blue, "1,0": blue, "0,1": amber, "1,1": amber, "0,2": violet, "1,2": violet}}
      - {type: array, title: "sum(axis=0)", values: [5, 7, 9], tones: {0: blue, 1: amber, 2: violet}}
  - title: "a.sum(axis=1)"
    text: "The **columns** disappear. One sum per row: [6, 15]."
    viz:
      - {type: grid, title: "a", cells: [[1, 2, 3], [4, 5, 6]], tones: {"0,0": blue, "0,1": blue, "0,2": blue, "1,0": amber, "1,1": amber, "1,2": amber}}
      - {type: array, title: "sum(axis=1)", values: [6, 15], tones: {0: blue, 1: amber}}
:::

## Three ways to choose

Think of the seating plan of a cinema:

:::compare
title: Who's meant?
tabs:
  - label: Slice
    text: |
      "Rows 1 to 3, seat 0."

      ```python
      a[0:2, 0]          # array([1, 4])
      a[:, -1]           # last column: array([3, 6])
      ```
  - label: Mask
    text: |
      "Everyone who's taller than …" A plan of True and False:

      ```python
      a[a > 3]                    # array([4, 5, 6])
      a[(a > 1) & (a < 5)]        # array([2, 3, 4])
      ```
      With `&` and `|`, and **brackets around every condition**. `and` gives an error here.
  - label: Index list
    text: |
      "Rows 1, 0, 1." In any order, repeats too.

      ```python
      a[[1, 0, 1]]
      ```
:::

:::quiz
questions:
  - q: "`x = np.array([1, 2, 3, 4]); x[x % 2 == 0] = 0`. What's x?"
    options: ["[0, 0]", "[1, 2, 3, 4]", "Error", "[1, 0, 3, 0]"]
    answer: 4
    why: "On the left-hand side a mask says where to write. All in one line, without if."
  - q: "a has the shape (100, 3): 100 points with x, y, z. The mean point?"
    options: ["a.mean()", "a.mean(axis=0)", "a.mean(axis=1)", "a.mean(axis=2)"]
    answer: 2
    why: "The 100 are to disappear, the 3 remain. So axis 0."
:::

## A window, not a copy

```python
a = np.arange(6).reshape(2, 3)     # [[0, 1, 2], [3, 4, 5]]
row = a[0]
row[0] = 9
a                                  # [[9, 1, 2], [3, 4, 5]]  changed!
```

A slice is a **view**, a window onto the same memory. That's intentional: from a crate of 8 GB, you don't want to copy something each time you look. If you want to change it without the original noticing: `a[0].copy()`.

With lists it was the other way round (`xs[:]` is a copy). Hence this surprises everyone once.

:::note
kind: warning
title: Narrow types overflow silently
text: "With `dtype=np.uint8` (0 to 255, as in images), 200 + 100 = **44**. No error, no warning. Before calculating, convert to a wider type: `img.astype(float)`."
:::

:::sort
prompt: View or copy?
buckets: [View, Copy]
items:
  - {text: "`a[10:20]`", into: View, why: "Slice."}
  - {text: "`a[a > 0]`", into: Copy, why: "The chosen ones aren't neatly next to each other, so they can't be a window."}
  - {text: "`a[[3, 1, 2]]`", into: Copy, why: "Index list."}
  - {text: "`a.T`", into: View, why: "The same numbers, only read in a different direction."}
  - {text: "`a * 2`", into: Copy, why: "New numbers, new array."}
:::

## Creating arrays

```python
np.zeros((2, 3))
np.arange(0, 10, 2)                  # array([0, 2, 4, 6, 8])
np.linspace(0, 1, 5)                 # array([0.  , 0.25, 0.5 , 0.75, 1.  ])
rng = np.random.default_rng(42)      # with a fixed start, the same every time
rng.integers(1, 7, size=5)           # five throws of a die
np.arange(6).reshape(2, -1)          # -1: work it out yourself
```

:::order
prompt: "Something with arrays doesn't work. What do you look at first?"
items:
  - "`x.shape` of everything involved"
  - "`x.dtype`"
  - "Whether there are missing values: `np.isnan(x).sum()`"
  - "Only then the formula"
why: "Most errors with NumPy are shape errors. Write the expected shape next to the line as a comment, it saves hours."
:::

:::video
youtube_id: QUT1VHiLmmI
title: "Python NumPy Tutorial for Beginners"
channel: freeCodeCamp.org
minutes: 58
why: "Goes through everything once, from creating to statistics. Good to type along with."
:::

:::think
prompt: |
  `temps` has the shape (365, 24): the temperature for each hour of a year. Write without a loop: the maximum per day, the number of days with more than 40 °C, the hour that's hottest on average.
answer: |
  ```python
  rng = np.random.default_rng(0)
  temps = 30 + 8 * np.sin(np.linspace(0, 2 * np.pi, 24)) + rng.normal(0, 2, (365, 24))

  daily_max = temps.max(axis=1)             # shape (365,)
  hot_days = (daily_max > 40).sum()         # True counts as 1
  hottest_hour = temps.mean(axis=0).argmax()  # 0 … 23
  ```

  Three building blocks:

  - **axis:** the hours should disappear → axis 1. The days should disappear → axis 0.
  - **Counting = summing a mask.** `(condition).sum()` counts, `(condition).mean()` gives the share.
  - **argmax** says *where* the largest is, max *how large*.

  Whoever writes this with loops needs ten lines, and two places at which hour and day can be mixed up. Here the shapes tell you whether it's right: after `max(axis=1)`, 365 numbers have to come out.
:::
