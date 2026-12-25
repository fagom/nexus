---
title: When shapes don't match but it works
level: intermediate
minutes: 12
summary: "Three prices, three discounts, nine results, without a loop. Broadcasting stretches the smaller array until it fits. And in a single line, you'll build the core of a semantic search."
outcomes:
  - Predict which shapes can be combined
  - Use None and keepdims deliberately
  - Tell * and @ apart
  - Calculate the similarity of many vectors in one line
key_points:
  - "Compare from the right. Equal, or one of them is 1."
  - A 1 is stretched. Nothing's actually copied.
  - "* is element by element, @ is matrix multiplication."
  - Bring to length 1, then @, and you have cosine similarity for all pairs.
references:
  - {kind: docs, title: "Broadcasting", url: "https://numpy.org/doc/stable/user/basics.broadcasting.html", source: NumPy, minutes: 12, why: "The rules, with drawings and a practical example at the end."}
  - {kind: course, title: "Computation on Arrays: Broadcasting", url: "https://jakevdp.github.io/PythonDataScienceHandbook/02.05-computation-on-arrays-broadcasting.html", source: Jake VanderPlas, minutes: 12, why: "The same three rules with cubes, and with worked examples."}
  - {kind: article, title: "A Visual Intro to NumPy", url: "https://jalammar.github.io/visual-numpy/", source: Jay Alammar, minutes: 15, why: "The section on matrix multiplication shows which row meets which column."}
interview:
  - q: Explain the rules of broadcasting.
    level: intermediate
    a: "I write the shapes one below the other, right-aligned. For every position from the right, they have to be equal, or one of them is 1 or missing. The result has the larger one in each position. (3,1) and (4,) become (3,4). (3,) and (4,) don't fit. The size-one dimension is only stretched logically, with a stride of zero, so it costs no memory. The result, however, is really created, and can be huge."
  - q: Cosine similarity of a query with a million vectors. How?
    level: intermediate
    a: "I normalise the vectors once when storing, so divide each by its length. Then the similarity is the dot product, one matrix-vector multiplication, V @ q. With a million times 768 in float32 that's 3 GB and well under a second. For the top 10 I use argpartition and sort only those. From some millions on, or if it's needed for many queries at once, I take an approximate index such as HNSW."
---
A shop before Diwali. Three prices: chai 20, samosa 30, jalebi 50. Three possible discounts: 10%, 20%, 50%. The owner wants a table with **all combinations**.

```python
import numpy as np

prices = np.array([20, 30, 50])
discounts = np.array([0.10, 0.20, 0.50])

prices[:, None] * (1 - discounts)
# array([[18., 16., 10.],
#        [27., 24., 15.],
#        [45., 40., 25.]])
```

3 numbers and 3 numbers become 9. How?

## Align from the right

Write the shapes one below the other, **right-aligned**. In each position, they must be **equal**, or one is **1** (or missing). A 1 is stretched.

:::slides
title: (3, 1) meets (3,)
frames:
  - title: "The shapes"
    text: "`prices[:, None]` makes a column out of the row: (3, 1). Below it (3,)."
    viz:
      - {type: table, rows: ["prices[:, None]", "discounts", "result"], cols: ["", " "], cells: [[3, 1], ["–", 3], [3, 3]], tones: {"0,1": active, "1,0": active, "2,0": found, "2,1": found}}
  - title: "The 1 is stretched"
    text: "The column's repeated to the right, the row downwards. **Only in the mind.** Nothing's copied in memory."
    viz:
      - {type: grid, title: "prices, stretched", cells: [[20, 20, 20], [30, 30, 30], [50, 50, 50]], tones: {"0,1": dim, "0,2": dim, "1,1": dim, "1,2": dim, "2,1": dim, "2,2": dim}}
      - {type: grid, title: "1 − discounts, stretched", cells: [["0.9", "0.8", "0.5"], ["0.9", "0.8", "0.5"], ["0.9", "0.8", "0.5"]], tones: {"1,0": dim, "1,1": dim, "1,2": dim, "2,0": dim, "2,1": dim, "2,2": dim}}
  - title: "Now both are the same size"
    text: "And it's multiplied element by element."
    viz:
      - {type: grid, title: result, cells: [[18, 16, 10], [27, 24, 15], [45, 40, 25]], tones: {"0,0": found}}
:::

:::sort
prompt: Does it fit?
buckets: [Fits, Doesn't fit]
items:
  - {text: "(3, 4) and (4,)", into: Fits, why: "4 = 4, the 3 meets nothing. Result (3, 4)."}
  - {text: "(3, 4) and (3,)", into: Doesn't fit, why: "From the right: 4 against 3. Wanted is (3, 1)."}
  - {text: "(3, 1) and (1, 4)", into: Fits, why: "Both are stretched: (3, 4)."}
  - {text: "(100, 100, 3) and (3,)", into: Fits, why: "An image, multiplied by one factor per colour."}
  - {text: "(5,) and (4,)", into: Doesn't fit, why: "Neither equal nor 1."}
:::

`None` in an index inserts an axis of length 1. `v[:, None]` is a column, `v[None, :]` a row.

## Subtract the mean per row

A table (students × subjects). From each mark, subtract the student's own average:

```python
marks = np.array([[60., 80., 100.], [40., 50., 60.]])
marks - marks.mean(axis=1, keepdims=True)
# array([[-20.,   0.,  20.],
#        [-10.,   0.,  10.]])
```

`marks.mean(axis=1)` has the shape (2,), and (2, 3) with (2,) doesn't fit. `keepdims=True` leaves the axis standing as a 1: (2, 1). Now it does.

:::note
kind: warning
title: The nasty case is the square one
text: "With a (3, 3) table and `mean(axis=1)` without `keepdims`, (3, 3) and (3,) **fits**. Only it subtracts from each *column* instead of each row. No error, wrong result. So always write `keepdims=True`, then the intention is right for every shape."
:::

:::quiz
questions:
  - q: "x has the shape (1000,). What's the shape of `x[:, None] - x[None, :]`?"
    options: ["(1000,)", "(2000,)", "(1000, 1000): the difference of everyone with everyone", "Error"]
    answer: 3
    why: "Practical and dangerous: with 100,000 instead of 1,000, that would be 10 billion numbers, 80 GB."
  - q: "Why does stretching cost no memory?"
    options: ["The step in this direction is simply 0: the same number is read again and again", "It's compressed", "It's on the disk", "It does cost it"]
    answer: 1
    why: "Only the result really is created in full size."
:::

## Two kinds of multiplying

:::compare
title: "* or @?"
tabs:
  - label: "* element by element"
    text: |
      Each with the one at the same place (plus broadcasting).

      ```python
      np.array([1, 2, 3]) * np.array([4, 5, 6])     # array([ 4, 10, 18])
      ```
  - label: "@ matrix multiplication"
    text: |
      Row times column, multiply and **add up**.

      ```python
      np.array([1, 2, 3]) @ np.array([4, 5, 6])     # 32
      ```
      For matrices: `(m, k) @ (k, n)` → `(m, n)`. The inner numbers must be equal and disappear.
  - label: Example
    text: |
      Baskets (customers × items) with a price list (items × shops): what does each customer pay in each shop?

      ```python
      baskets = np.array([[2, 1], [0, 3]])        # 2 customers, 2 items
      price = np.array([[10, 12, 9], [50, 45, 60]])  # 2 items, 3 shops
      baskets @ price
      # array([[ 70,  69,  78],
      #        [150, 135, 180]])
      ```
      (2, **2**) @ (**2**, 3) → (2, 3).
:::

## The core of a semantic search

An embedding model turns text into a list of numbers. Similar texts get similar directions. How similar? The **angle** between the arrows, more precisely its cosine.

If all the arrows have length 1, the cosine's simply the dot product. So:

```python
docs = np.array([[1., 0., 1.],     # "refund policy"
                 [0., 2., 0.],     # "pasta recipe"
                 [2., 0., 1.]])    # "money back"
query = np.array([1., 0., 1.])

def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)

scores = unit(docs) @ unit(query)
scores.round(3)                    # array([1.   , 0.   , 0.949])
np.argsort(-scores)[:2]            # array([0, 2])
```

:::diagram
title: One line compares with all
nodes:
  d: dataset 0,0 Documents | (n, k)
  q: user 0,2.8 Query | (k,)
  u: worker 4,1.4 Length 1
  s: service 8,1.4 "@" | (n,)
  t: panel 12,1.4 Best ones
links: ["d -> u", "q -> u", "u -> s", "s -> t"]
hot: [s]
caption: "(n, k) @ (k,) → (n,): one similarity per document. A vector database does the same, only with an index so that it needn't look at all of them."
:::

Do the bringing-to-length-1 for the documents only **once**, when storing.

:::order
prompt: "How do you write a formula with arrays without going mad?"
items:
  - "Write down which shape each input has"
  - "Write down which shape should come out"
  - "See which axis has to disappear (sum, @) and which is missing (None)"
  - "Write the line, with the shapes as a comment"
  - "Try it with small, **different** sizes, such as (2, 3)"
why: "With (3, 3) many errors don't show, because everything fits by chance."
:::

:::video
youtube_id: oG1t3qlzq14
title: "Numpy Array Broadcasting In Python Explained"
channel: mCoding
minutes: 13
why: "The rules with many examples, and what happens in memory."
:::

:::think
prompt: |
  1,000 customers with coordinates (1000, 2), 5 warehouses (5, 2). For every customer you want the nearest warehouse, without a loop. Which shapes occur on the way?
answer: |
  ```python
  rng = np.random.default_rng(1)
  customers = rng.uniform(0, 100, (1000, 2))
  depots = rng.uniform(0, 100, (5, 2))

  diff = customers[:, None, :] - depots[None, :, :]   # (1000, 1, 2) - (1, 5, 2) → (1000, 5, 2)
  dist2 = (diff ** 2).sum(axis=-1)                    # (1000, 5)
  nearest = dist2.argmin(axis=1)                      # (1000,)
  ```

  1. **Everyone with everyone:** put a 1 into both in the other's place, so that both are stretched.
  2. The last axis (x and y) disappears when summing.
  3. The warehouse axis disappears with `argmin`.

  The root isn't necessary: whoever has the smallest square also has the smallest distance.

  The intermediate result has 10,000 numbers, harmless. With a million customers and 10,000 warehouses, it'd be 160 GB. Then go in portions (10,000 customers at a time), or use a tree (`scipy.spatial.cKDTree`).

  By the way, that's exactly one step of **k-means**, the grouping method: assign everyone to the nearest centre, then move the centres.
:::
