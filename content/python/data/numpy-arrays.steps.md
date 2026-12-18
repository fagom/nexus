## 1
### Array: shape and type

Think of two ways to carry 100 identical steel tiffin boxes. In the first, each box sits in its **own cloth bag** with a label, and the bags are scattered around a room; to add a lid to every box you walk around opening each bag. In the second, all 100 boxes are **stacked in one crate**, same size, same material, in a straight row; one worker with a trolley moves the whole crate at once. A Python **list** is the first: every element is a separate Python object somewhere in memory, with its own type information, and the list holds pointers to them. A NumPy **array** is the second: one contiguous block of memory holding values of **one type**, packed tightly.

The caption: *"`np.array`, `np.zeros`, `np.arange` and `reshape` make arrays."* The picture shows one box: `list`, the starting point we'll convert.

### What NumPy is and why it exists

**NumPy** ("Numerical Python") is the library underneath almost all numeric work in Python: pandas, scikit-learn, Matplotlib, PyTorch's tensors and every embedding or vector-search tool you'll meet in the AI modules all build on it. Its single idea is the **`ndarray`**: an *n-dimensional array*, a grid of numbers of one type, with operations written in fast compiled code.

Why not just use a list?

| | Python list | NumPy array |
|---|---|---|
| Elements | Any mix of objects | One type (`dtype`) |
| Memory layout | Array of pointers to separate objects | One contiguous block of raw values |
| `[1, 2, 3] * 2` | `[1, 2, 3, 1, 2, 3]` (repeats) | `array([2, 4, 6])` (arithmetic) |
| Loop speed | Python bytecode per element | Compiled loop (C) over the block |
| Typical 1-million-number sum | tens of milliseconds | about a millisecond |
| Memory for 1 million ints | roughly 8 MB of pointers plus ~28 bytes per int object (tens of MB) | 8 MB (int64) |

The speed difference comes from two things: no per-element Python overhead, and the CPU being able to stream through memory in a straight line. This style of "operate on whole arrays at once" is called **vectorisation** (step 3).

NumPy is not in the standard library; you install it (`pip install numpy` or `uv add numpy`) and import it by convention as `np`:

```python
import numpy as np
```

### Making arrays from a list

```python
import numpy as np

prices = [250, 300, 275, 310]
a = np.array(prices)
print(a)            # [250 300 275 310]
print(a.dtype)      # int64
print(a.shape)      # (4,)
print(a.ndim)       # 1
print(a.size)       # 4
print(a.nbytes)     # 32  (4 values x 8 bytes)
```

Four properties describe any array:

| Property | Meaning | Here |
|---|---|---|
| `dtype` | The type of every element | `int64` (64-bit integer) |
| `shape` | A tuple with the length along each dimension (axis) | `(4,)` (one axis, four items) |
| `ndim` | Number of axes | 1 |
| `size` | Total number of elements | 4 |

Learn to read the **shape** tuple fluently, because most NumPy errors are shape errors. `(4,)` is a 1-D array of 4 numbers (a "vector"). `(3, 4)` is a 2-D grid with 3 rows and 4 columns (a "matrix"). `(2, 3, 4)` is 2 matrices stacked, each 3×4 (a "tensor"). In an image, the shape `(height, width, 3)` means rows, columns, colour channels.

### The `dtype`: one type for the whole array

Every element has the same type, which is what lets NumPy pack them tightly:

```python
print(np.array([1, 2.5]).dtype)      # float64   (the int was promoted to float)
print(np.array([1, "a"]).dtype)      # <U21      (everything became text!)
```

When you mix types, NumPy **promotes** them to one that fits all (int → float → text). Watch for this: a stray string silently turns your numbers into text.

Common dtypes:

| dtype | Meaning | Bytes per item |
|---|---|---|
| `int8`, `int16`, `int32`, `int64` | Signed whole numbers | 1, 2, 4, 8 |
| `uint8` | Unsigned 0–255 (image pixels) | 1 |
| `float32`, `float64` | Decimals (about 7 and 15 digits of precision) | 4, 8 |
| `bool` | True/False | 1 |
| `str` (`<U..`), `object` | Text, or arbitrary Python objects (loses the speed) | varies |
| `datetime64` | Dates and times | 8 |

You choose a dtype when you create an array, or convert later:

```python
a32 = np.array([250, 300], dtype=np.float32)
b = a.astype(np.float64)       # astype returns a NEW array
```

**Integer overflow** is real, because the width is fixed:

```python
x = np.array([1, 2, 3], dtype=np.int8)       # int8 holds -128..127
print(x + np.array([127], dtype=np.int8))    # [-128 -127 -126]  (wrapped around!)
```

Python's own `int` never overflows, but NumPy's fixed-width integers do. Use a wide enough type. **Float32 versus float64** is a classic trade: float32 halves memory (important for millions of embeddings) at the cost of precision. Embedding vectors in vector databases are usually float32.

### Creating arrays without typing the values

| Function | Result |
|---|---|
| `np.zeros((2, 3))` | 2×3 grid of `0.` |
| `np.ones(3)` | `[1. 1. 1.]` |
| `np.full((2, 2), 7)` | 2×2 grid of 7s |
| `np.arange(0, 10, 3)` | `[0 3 6 9]` (like `range`, but an array; the end is exclusive) |
| `np.linspace(0, 1, 5)` | `[0. 0.25 0.5 0.75 1.]` (5 evenly spaced points; **end included**) |
| `np.eye(3)` | 3×3 identity matrix |
| `np.random.default_rng(0).random(3)` | 3 random floats in [0, 1), reproducible with the seed |
| `np.empty(5)` | Uninitialised memory (fast, contains garbage until you fill it) |

```python
rng = np.random.default_rng(42)          # modern, seedable random generator
noise = rng.normal(0, 1, size=5)         # 5 samples from a standard normal
pick = rng.integers(0, 100, size=3)      # 3 random whole numbers 0..99
```

Use `default_rng(seed)` (not the old `np.random.seed`) so experiments are reproducible; the seed is what makes "the same result on every run" possible, which matters for tests and for sharing results.

### Shape and `reshape`

The same 12 numbers can be arranged as a row, a 3×4 grid, a 2×6 grid or a 2×2×3 block. `reshape` changes the arrangement without changing the data:

```python
m = np.arange(12).reshape(3, 4)
print(m)
# [[ 0  1  2  3]
#  [ 4  5  6  7]
#  [ 8  9 10 11]]
print(m.T.shape)               # (4, 3)    transpose: swap rows and columns
print(m.reshape(-1).shape)     # (12,)     -1 means "work this dimension out"
print(m.reshape(2, -1).shape)  # (2, 6)
```

The rule: the product of the new shape must equal `size` (3 × 4 = 12 = 2 × 6). Use `-1` for one unknown dimension. `reshape` usually returns a **view**: the same memory with a new shape, not a copy. Changing one changes the other (the same aliasing idea as in the values lesson, now for arrays).

### The three axes of thinking

```
axis 0 ──▶ down the rows        m.sum(axis=0) → one number per COLUMN: [12 15 18 21]
axis 1 ──▶ across the columns   m.sum(axis=1) → one number per ROW:    [ 6 22 38]
no axis    → every element       m.sum()        → 66
```

"Which axis?" is the commonest confusion: `axis=0` **collapses the rows** (so you get a result per column) and `axis=1` **collapses the columns** (a result per row). Memorise it by saying: "the axis I name is the one that disappears".

### Converting back and forth

```python
a.tolist()                   # back to a Python list
np.array(some_list)          # list → array
list_of_floats = [float(x) for x in a]    # a list of plain Python floats
```

Arrays of numbers also interoperate directly with pandas (`pd.Series(a)`) and with every machine-learning library.

### Reading the diagram

One box: `list`. **We start from an ordinary Python list of numbers, and the next boxes show it being converted into an array that has a fixed shape and a dtype; that conversion (`np.array`) is the entry door to everything else in this module.** Say what happens to the dtype when one element in the list is a string.

### What an interviewer will push on

*"Why is a NumPy array faster than a list?"* "An array stores raw values of one type in one contiguous block, so there is no pointer chasing or per-object type checking, and arithmetic runs in compiled loops that the CPU can stream through; a list holds pointers to separate Python objects and every operation is interpreted bytecode."

*"What are `shape` and `dtype`?"* "`shape` is the tuple of lengths along each axis, for example `(3, 4)` for 3 rows and 4 columns; `dtype` is the single type shared by all elements, such as `int64` or `float32`, which determines memory per element and the arithmetic that applies."

> **New words**
> - **NumPy:** the core Python library for numeric arrays.
> - **`ndarray`:** NumPy's n-dimensional array type.
> - **`dtype`:** the one element type of an array.
> - **Shape:** the tuple of lengths along each axis.
> - **Axis:** one dimension of an array (0 = rows, 1 = columns for 2-D).
> - **Vectorisation:** doing an operation on a whole array at once.
> - **View:** an array sharing memory with another.
> - **Promotion:** automatically converting to a wider common dtype.

### Check yourself

**1. What is the shape of `np.zeros((3, 4))` and how many elements does it hold?**
`(3, 4)` and 12 elements.

**2. What does `m.sum(axis=0)` return for a 3×4 array?**
Four numbers, one per column, because axis 0 (the rows) is collapsed.

## 2
### Index: slice, mask, pick

The caption: *"`a[1:3, 0]`, `a[a > 0]`, `a[[2, 0]]`."* The picture adds `ndarray(shape, dtype)` and `vectorised op`: `list → ndarray(shape, dtype) → vectorised op`.

### Three ways to choose elements

Think of a **seating chart for a cricket stadium**: you can ask for "seats in rows 3 to 5, column 1" (a **region**), "every seat that is occupied" (a **condition**), or "seat 40 and seat 7, exactly" (a **list of addresses**). NumPy supports all three, and each has a different rule about copies.

| Style | Syntax | Returns | Copy or view? |
|---|---|---|---|
| **Basic indexing and slicing** | `a[2]`, `a[1:3]`, `a[::2]`, `m[1:3, 0]` | element or sub-array | **View** (shares memory) |
| **Boolean mask** | `a[a > 0]` | elements where the mask is True | **Copy** |
| **Integer-array ("fancy") indexing** | `a[[2, 0]]` | elements at those positions, in that order | **Copy** |

### Basic indexing and slicing

For a 1-D array it matches Python lists: `a[start:stop:step]`, stop exclusive, negatives count from the end. For 2-D arrays, give one index or slice **per axis**, separated by commas:

```python
m = np.arange(12).reshape(3, 4)
# [[ 0  1  2  3]
#  [ 4  5  6  7]
#  [ 8  9 10 11]]

print(m[1, 2])        # 6                row 1, column 2
print(m[-1])          # [ 8  9 10 11]    last row (second index omitted = all columns)
print(m[:, 1])        # [1 5 9]          every row, column 1
print(m[1:3, 0])      # [4 8]            rows 1 and 2, column 0
print(m[:2, 1:3])     # [[1 2] [5 6]]    a 2×2 sub-block
```

Read `m[1:3, 0]` as "rows 1 up to 3 (so 1 and 2), and column 0". A bare `:` means "all along this axis".

**Slices are views, not copies.** This is the single most surprising NumPy behaviour:

```python
s = np.array([5, -2, 8, 0, -7])
piece = s[1:3]          # [-2  8]
piece[0] = 99
print(s)                # [ 5 99  8  0 -7]    the original changed!
```

Why? Copying a million-element slice would be wasteful, so NumPy gives you a window onto the same memory. When you need an independent copy, say so: `piece = s[1:3].copy()`. (Python lists do the opposite: a slice of a list is a new list.) Check with `np.shares_memory(a, b)` or `b.base is a`.

### Boolean masks: choose by condition

A comparison on an array produces an array of booleans, a **mask**:

```python
s = np.array([5, -2, 8, 0, -7])
mask = s > 0
print(mask)            # [ True False  True False False]
print(s[mask])         # [5 8]
print(s[s > 0])        # [5 8]            the usual one-liner
print((s > 0).sum())   # 2                True counts as 1: "how many are positive?"
print((s > 0).mean())  # 0.4              True as 1, so the mean is the fraction: 40%
```

Masks are how you **filter** without a loop; the same idea carries straight into pandas row filtering (the selecting lesson). Because `True` is 1 and `False` is 0, `sum` counts matches and `mean` gives the proportion, which are very common in data analysis ("what fraction of requests failed?").

Combine conditions with `&` (and), `|` (or), `~` (not), **with parentheses** around each comparison because `&` binds tighter than `>`:

```python
ages = np.array([17, 25, 40, 65, 70])
print(ages[(ages >= 18) & (ages < 65)])      # [25 40]
print(ages[(ages < 18) | (ages >= 65)])      # [17 65 70]
# ages[ages >= 18 and ages < 65]  → ValueError: truth value of an array is ambiguous
```

Python's `and`/`or` can't handle a whole array's worth of True/False (it doesn't know whether "the array is true" means *any* or *all*), so NumPy requires `&`, `|`.

**Assigning through a mask** replaces many values in one statement:

```python
v = s.copy()
v[v < 0] = 0           # clip negatives to zero
print(v)               # [5 0 8 0 0]
```

And `np.where(condition, if_true, if_false)` builds a new array choosing per element:

```python
print(np.where(s > 0, 1, 0))     # [1 0 1 0 0]
```

Here `s` is `[5, -2, 8, 0, -7]` (before any slice edits), and note that `0` itself is not greater than 0, so it gets the `0` label. Calling `np.where(condition)` with a single argument instead returns the *positions* of the True entries.

### Integer-array indexing: pick by position

Give a list or array of positions and get those elements in that order, repeats allowed:

```python
s = np.array([5, -2, 8, 0, -7])
print(s[[2, 0]])         # [8 5]
print(s[[4, 4, 1]])      # [-7 -7 -2]
```

It is how you re-order or sample: `a[np.argsort(a)]` sorts, `data[rng.choice(len(data), 3, replace=False)]` takes a random sample. For 2-D arrays, `m[[0, 2]]` picks whole rows 0 and 2.

Useful position-finders: `np.argmax(a)` / `np.argmin(a)` (index of the biggest / smallest), `np.argsort(a)` (the order that would sort it: `[4 1 3 0 2]` for `s`), `np.where(mask)[0]` (positions where True).

```python
scores = np.array([0.2, 0.9, 0.5])
best = np.argmax(scores)                  # 1
top2 = np.argsort(scores)[::-1][:2]       # [1 2]   the two highest, best first
```

This `argsort` + slice pattern is exactly how "top-k" results are picked in vector search (the next lesson).

### Combining them

```python
m = np.arange(12).reshape(3, 4)
print(m[m[:, 0] > 3])                # rows whose first column exceeds 3
# [[ 4  5  6  7]
#  [ 8  9 10 11]]
m[m % 2 == 0] = -1                   # set every even number to -1
```

### Copies versus views: a quick rule

- **Slice** (`:`) → view: writes go through to the original
- **Mask or integer list** → copy: writes to the result do **not** affect the original; but assigning *into* the original through a mask (`a[mask] = 0`) does change it
- `reshape`, transpose (`.T`) → usually views
- `a.copy()` → always an independent copy

When a bug reads "I changed one array and another changed too", suspect a view.

### Reading the diagram

Three boxes: `list`, `ndarray(shape, dtype)` and `vectorised op`. **The middle box is the array, whose shape and type tell you which indexing forms make sense, and the arrow into the last box shows that after selecting what you want, the operations apply to those elements all at once.** Say which of the three indexing styles returns a view and which return copies.

### What an interviewer will push on

*"Is a NumPy slice a copy?"* "No, basic slicing returns a view sharing memory with the original, so modifying it changes the original; boolean-mask and integer-array indexing return copies. I use `.copy()` when I need independence."

*"How do you filter an array by a condition without a loop?"* "Build a boolean mask with a comparison, such as `a > 0`, combine masks with `&`, `|` and parentheses, and index with it: `a[(a > 0) & (a < 10)]`; the mask can also be used for assignment or counted with `sum` and `mean`."

> **New words**
> - **Slice:** a range of positions like `a[1:3]`.
> - **Boolean mask:** an array of True/False used to select.
> - **Fancy indexing:** selecting with a list of integer positions.
> - **View versus copy:** shares memory / independent data.
> - **`np.where`:** per-element choice or positions of True.
> - **`argsort` / `argmax`:** positions that sort / the index of the maximum.
> - **`&`, `|`, `~`:** element-wise and, or, not.
> - **Top-k:** the k highest-scoring items.

### Check yourself

**1. If `piece = a[1:3]` and you set `piece[0] = 99`, what happens to `a`?**
It changes too, because basic slices are views.

**2. Why does `a[a > 0 and a < 10]` raise an error?**
`and` needs a single truth value, but an array has many; use `&` with parentheses.

## 3
### Vectorise: no loop

The caption: *"`(a - a.mean()) / a.std()` runs over every element at once."* The picture's last box: `result`.

### Operating on the whole crate

Back to the crate of tiffin boxes: "put a lid on every box" is *one* instruction to the trolley worker, not 100 separate trips. In NumPy, arithmetic on an array applies to **every element** without you writing a loop. This is **vectorisation**.

```python
prices = np.array([250, 300, 275, 310])

print(prices * 2)          # [500 600 550 620]
print(prices + 10)         # [260 310 285 320]
print(prices * 1.18)       # [295.  354.  324.5 365.8]     add 18% GST to all
print(prices ** 2)         # [ 62500  90000  75625  96100]
print(np.sqrt(np.array([1, 4, 9])))     # [1. 2. 3.]
```

A scalar combined with an array is applied to each element; two arrays **of the same shape** are combined position by position:

```python
price = np.array([15, 20, 30])
qty   = np.array([2, 3, 1])
print(price * qty)         # [30 60 30]       element-wise, not a dot product
print((price * qty).sum()) # 120              total revenue
```

The loop version, for comparison:

```python
total = 0
for p, q in zip(price, qty):      # Python-level loop: slow for big arrays
    total += p * q
```

For three numbers there's no difference you'd notice. For ten million, the vectorised line takes tens of milliseconds and the Python loop takes seconds. **The rule: if you're writing a `for` loop over array elements, there's probably a vectorised way.**

### Universal functions ("ufuncs")

Element-wise operations are implemented as **ufuncs**: `np.add`, `np.multiply`, `np.sqrt`, `np.exp`, `np.log`, `np.abs`, `np.sin`, `np.maximum`, `np.clip` and more. The operators (`+`, `*`) call them under the hood.

```python
print(np.clip(np.array([5, -2, 8]), 0, 6))     # [5 0 6]    force values into 0..6
print(np.maximum(np.array([1, 5]), 3))          # [3 5]
x = np.array([0.0, 1.0, 2.0])
print(np.exp(x).round(3))                       # [1.    2.718 7.389]
```

### Aggregations: many numbers → one

| Function | Result |
|---|---|
| `a.sum()`, `a.mean()`, `a.min()`, `a.max()` | The obvious |
| `a.std()`, `a.var()` | Spread (population standard deviation / variance by default) |
| `a.cumsum()` | Running totals: `np.cumsum([1, 2, 3])` → `[1 3 6]` |
| `np.diff(a)` | Differences between neighbours: `np.diff([1, 4, 9])` → `[3 5]` |
| `a.argmax()`, `a.argmin()` | Positions of extremes |
| `np.median(a)`, `np.percentile(a, 90)` | Typical value / a cut-off |

On 2-D arrays, an `axis` chooses what to collapse, as in step 1:

```python
m = np.arange(12).reshape(3, 4)
print(m.sum(axis=0))      # [12 15 18 21]    per column
print(m.sum(axis=1))      # [ 6 22 38]       per row
print(m.mean(axis=0))     # [4. 5. 6. 7.]
```

### Standardising: the lesson's formula

The caption's expression turns raw numbers into **z-scores**: how many standard deviations each value lies from the average. It makes different scales comparable (rupees and kilometres, say), and many machine-learning methods work better with it.

```python
x = np.array([2, 4, 4, 4, 5, 5, 7, 9])
print(x.mean())                    # 5.0
print(x.std())                     # 2.0
z = (x - x.mean()) / x.std()
print(z)                           # [-1.5 -0.5 -0.5 -0.5  0.   0.   1.   2. ]
```

Trace it: `x.mean()` is a single number (5.0). `x - 5.0` subtracts it from **every** element: `[-3 -1 -1 -1 0 0 2 4]`. Dividing by `x.std()` (2.0) scales each: `[-1.5 -0.5 -0.5 -0.5 0 0 1 2]`. Three operations, no loop. The result has mean 0 and standard deviation 1. A value of 9 is 2 standard deviations above the average; a value of 2 is 1.5 below it.

(This works because of **broadcasting**: a single number is stretched to match the array. The next lesson explains the general rule, which lets you subtract a *column average per column* from a whole matrix.)

### `NaN`: the missing number

Floats have a special value, `np.nan` ("not a number"), used for missing data. It is *contagious*:

```python
x = np.array([1.0, np.nan, 3.0])
print(x.mean())             # nan       one NaN poisons the result
print(np.nanmean(x))        # 2.0       the nan-aware version ignores it
print(np.isnan(x))          # [False  True False]
x == np.nan                 # always False! use np.isnan, never ==
```

`np.nansum`, `np.nanmax`, `np.nanstd` exist too. Integer arrays cannot hold NaN (so a column of integers with a gap becomes float; pandas has special nullable types for that, in the cleaning lesson).

### Floating-point comparison

```python
print(0.1 + 0.2 == 0.3)            # False
print(np.isclose(0.1 + 0.2, 0.3))  # True
```

Decimals like 0.1 can't be stored exactly in binary, so compare floats with `np.isclose` / `np.allclose`, not `==` (the same advice as `pytest.approx` in the testing lesson).

### Writing code that stays vectorised

| Instead of | Write |
|---|---|
| `for x in a: out.append(x * 2 if x > 0 else 0)` | `np.where(a > 0, a * 2, 0)` |
| Loop to count matches | `(a > 0).sum()` |
| Loop to find the biggest | `a.max()`, `a.argmax()` |
| Nested loops over rows and columns | Operate on whole rows/columns with an `axis` |
| Building an array by repeated `np.append` (each call copies everything) | Collect in a list then `np.array(...)` once, or preallocate with `np.zeros` |

Two caveats: vectorised code creates **temporary arrays** (`(x - m) / s` makes an intermediate), so memory can double for very large data; and sometimes a clear loop over 20 items is perfectly fine. Optimise what's big.

### A complete worked example

Revenue per day for a week (₹ thousands), find the busy days and a "normalised" view:

```python
daily = np.array([42.0, 38.0, 45.0, 60.0, 71.0, 95.0, 88.0])   # Mon..Sun

print(daily.mean().round(2))                   # 62.71
print(daily.max(), daily.argmax())             # 95.0 5        (index 5 = Saturday)
busy = daily > daily.mean()
print(busy)                                    # [False False False False  True  True  True]
print(daily[busy].sum())                       # 254.0         revenue on above-average days
print((daily[busy].sum() / daily.sum() * 100).round(1))   # 57.9   percent of the week's revenue
z = (daily - daily.mean()) / daily.std()
print(z.round(2))                              # [-0.98 -1.17 -0.84 -0.13  0.39  1.53  1.2 ]
```

Saturday's z-score of 1.53 says it sold about one and a half standard deviations above the week's average, while Tuesday's -1.17 was the weakest relative to the usual spread. The shape of the code is the point: mean, mask, sum, ratio, standardise, each one line with no loop.

### The whole answer, in one minute

> "A NumPy `ndarray` is a fixed-type, contiguous block of values described by its shape and dtype, so operations run as compiled loops instead of Python bytecode over separate objects, which is why it's far faster and smaller than a list. I create arrays with `array`, `zeros`, `arange`, `linspace` and the random generator, and reshape them (a view) while keeping the element count; the `axis` argument names the dimension that is collapsed. For selection I use slices, which are views that share memory, boolean masks combined with `&` and `|` for filtering and assigning, and integer arrays or `argsort` for picking and ranking, the last two producing copies. Vectorised arithmetic and ufuncs apply to every element at once, aggregations such as sum, mean and std reduce along an axis, and an expression like `(a - a.mean()) / a.std()` standardises the data with no loop; I use `nan`-aware functions for missing values, `isclose` for float comparison, and watch for dtype promotion and integer overflow."

### Reading the diagram

Four boxes: `list`, `ndarray(shape, dtype)`, `vectorised op` and `result`. **The list becomes a typed array, one operation is applied across all of it, and the result comes back as another array (or a single number for an aggregation), so the whole path has no Python loop in it.** Say what `(a - a.mean()) / a.std()` produces and why it contains no loop.

### What an interviewer will push on

*"What is vectorisation and why does it matter?"* "Expressing an operation on whole arrays so NumPy runs one compiled loop in C over contiguous memory, instead of a Python-level loop per element; it is typically tens to hundreds of times faster and shorter, and it is the style pandas and ML libraries expect."

*"What are the pitfalls with NaN?"* "NaN propagates through arithmetic and aggregations, `nan == nan` is False so you must use `isnan`, and integer arrays can't store it, so missing data forces float dtype; the `nan*` functions or masking handle it."

> **New words**
> - **Vectorised operation:** one operation applied to every element.
> - **Ufunc:** a universal, element-wise NumPy function.
> - **Aggregation:** reducing many numbers to one (sum, mean).
> - **z-score:** a value expressed in standard deviations from the mean.
> - **`NaN`:** the floating-point "not a number" for missing data.
> - **`np.isclose`:** tolerance-based float comparison.
> - **Temporary array:** an intermediate created by an expression.
> - **Standardise:** subtract the mean, divide by the standard deviation.

### Check yourself

**1. What does `price * qty` do for two arrays of the same shape?**
Multiplies position by position, giving an array of the same shape.

**2. Why is `x == np.nan` useless for finding missing values?**
NaN is never equal to anything, even itself; use `np.isnan(x)`.
