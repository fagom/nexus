## What an array is

A NumPy array is a block of memory holding values of one type, plus a shape and strides that say how to walk it. That is why it is compact and fast: a million `float64` values take about 8 MB, and arithmetic runs in compiled loops over contiguous memory. A Python list of floats stores a reference to a separate object for each value and needs several times as much.

## Types and limits

The `dtype` is fixed. Integers have a fixed width and, unlike Python integers, wrap around silently when array arithmetic overflows. `float32` halves memory and keeps about seven significant digits, which is often enough for model weights and not enough for money or large counters. Assigning a float into an integer array truncates it.

## Views and copies

Basic slicing returns a view: a new shape over the same memory, so writing to the slice changes the original. Indexing with a list of positions or a boolean mask returns a copy. `np.shares_memory` settles doubts, and `.copy()` states intent.

## Vectorising

Express work as operations on whole arrays: `a * b`, `a.sum(axis=0)`, `np.where(a > 0, a, 0)`. A Python loop over elements loses nearly all the advantage, and `np.vectorize` is only a convenient loop, not a speed-up. Order of arrays in memory matters for large data: reading along contiguous rows is kinder to the CPU cache than jumping down columns.

## Worked example: standardising features

```python
import numpy as np

def standardise(x: np.ndarray):
    mean = x.mean(axis=0)
    std = x.std(axis=0)
    std = np.where(std == 0, 1.0, std)     # a constant column stays at zero
    return (x - mean) / std, mean, std

rng = np.random.default_rng(7)
train = rng.normal(50, 10, size=(1000, 3))
scaled, mean, std = standardise(train)
new_row = (np.array([60.0, 40.0, 50.0]) - mean) / std
```

`axis=0` gives one statistic per column. The guard against a zero deviation prevents a column of identical values turning into `NaN` and spreading through later calculations. Returning `mean` and `std` matters most: new data must be scaled with the numbers learned from training data, not with its own.

## Testing and reviewing numerical code

Compare arrays with `np.testing.assert_allclose` and state the tolerance, since results can differ in the last digits between machines and library builds. Test the shapes and dtype as well as the values: a function that quietly returns `float64` where `float32` was expected doubles the memory of everything downstream. Include an empty array, a single row, a constant column and a `NaN` in the cases, because each breaks a different assumption. Keep a small hand-calculated example whose answer a reviewer can verify on paper. When reading numerical code in review, ask of every line what its input shape and output shape are, whether it returns a view or a copy, and whether any intermediate is much larger than the result. Those three questions find most problems before they reach real data.

## Decisions and trade-offs

- **`float32` or `float64`?** Half the memory and faster on many machines, against precision that can bite in long sums.
- **In place or new array?** `a *= 2` saves memory and destroys the original, which others may hold a view of.
- **NumPy or plain Python?** For a handful of values or mixed types, ordinary code is clearer and often faster.
- **Sparse or dense?** Mostly-zero data belongs in a sparse structure.

## How it fails

- Modifying a slice and unknowingly changing the source.
- Integer overflow producing negative totals with no error.
- `NaN` turning every mean into `NaN`; use `np.nanmean` only after deciding that ignoring gaps is right.
- Comparing floats with `==` instead of `np.isclose`.
- A shape `(n,)` mixed with `(n, 1)`, which broadcasts to an `n` by `n` result.
- Running out of memory because an intermediate expression creates several temporary arrays the size of the input.

## In production

Check shapes and dtypes where data enters, with an explicit assertion or a clear error. Seed a `Generator` and pass it around so results can be reproduced. Estimate memory as rows × columns × bytes per value before loading, and process in chunks or use `np.memmap` when it does not fit.

The numerical libraries underneath may use several threads. In a container with a low CPU limit, or with many worker processes, they can oversubscribe the machine; limit them with environment variables such as `OMP_NUM_THREADS` and measure. Save arrays with `np.save` or a columnar format, and do not load pickled arrays from untrusted sources (`allow_pickle=False` is the default for that reason).

## Interview follow-ups

**Why is NumPy fast?** Values of one type sit together in memory and loops run in compiled code, instead of following a pointer to a Python object for every element.

**View or copy?** Basic slicing gives a view that shares memory; indexing with a list or a boolean mask gives a copy. `np.shares_memory` settles it.

In review, look for implicit type changes: integer division, silent overflow in small integer types and `float32` sums that lose precision over millions of values. State the dtype where it matters.

## Check yourself

For an array of shape `(3, 4)`, what are the shapes of `a.sum(axis=0)`, `a[1]`, `a[:, 1]` and `a[:, 1:2]`? Which of the last three share memory with `a`, and what follows if you assign into them?
