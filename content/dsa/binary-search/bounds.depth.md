## Real costs and memory

`O(log n)` steps, each likely a cache miss on large arrays; layouts such as B-trees do better on disk and memory. Computing the midpoint as `(lo + hi) / 2` can overflow in fixed-width integers. Off-by-one errors are the usual bug, so state the invariant.

## Where it is used

Database index lookups, finding the commit that introduced a bug (`git bisect`), version and time-range lookups.

## A worked example

The first position where a value could be inserted:

```python
def lower_bound(a, x):
    lo, hi = 0, len(a)          # answer is in [lo, hi]
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] < x:
            lo = mid + 1        # mid is too small
        else:
            hi = mid            # mid might be the answer
    return lo
```

In `[1, 3, 3, 3, 8]`, looking for 3 returns 1, the first 3. Changing the test to `a[mid] <= x` gives the upper bound, 4, and the difference, 3, is the number of occurrences. Looking for 9 returns 5, the length, which correctly means “after everything”.

The loop works because of one invariant: everything left of `lo` is smaller than x and everything from `hi` on is at least x. The range shrinks on every pass, since `mid` is always below `hi`, and when `lo` meets `hi` that point is the boundary. Python provides this as `bisect_left` and `bisect_right`.

More generally, binary search finds where a condition flips from false to true, not only a value in an array.

## Common mistakes

- Mixing conventions, such as `hi = len(a) - 1` with `while lo < hi`, which can never return the end.
- `lo = mid` with a mid rounded down, which loops for ever on two elements.
- Reading `a[lo]` without checking that `lo` is within the array.
- Overflow of `lo + hi` in fixed-width languages; use `lo + (hi - lo) / 2`.
- Searching data that is not sorted by the property tested.

## What interviewers probe

They watch the boundaries. Say your invariant before writing the loop, then check it on an empty array, one element, a missing value and duplicates. Know the cost: O(log n), about 30 steps for a billion items. Be ready to apply it to a version history, finding the first bad release, which is exactly the lower bound of a false-then-true sequence, as `git bisect` does.

For data on disk, a B-tree is the same idea with a high branching factor, so each step reads one page and eliminates far more than half.

## Check yourself

**How do you find the last value not greater than x?** `upper_bound(a, x) - 1`, and check that the result is not −1.

**Why not stop early when `a[mid] == x`?** It would return some occurrence, not the first, and the simpler loop is harder to get wrong.

## Practice problems

1. **Plain search.** Return the index or −1.
2. **Search insert position.** Exactly the lower bound.
3. **First and last position of a value.** Lower bound of x, and lower bound of x + 1 minus one for integers. Check that the value is present.
4. **First bad version.** A false-then-true predicate with an expensive test.
5. **Integer square root.** Find the last m with `m * m <= n`, rounding the midpoint up.
6. **Search a 2-D matrix** whose rows are sorted and each starts after the previous ends. Treat it as one array of length r × c, with `divmod(mid, c)` giving the cell.
7. **Median of two sorted arrays.** Binary search the split point of the shorter array, O(log min(m, n)). Attempt it only after the others are comfortable.

Keep one template and derive the variants from it: find the first index where a condition becomes true. Then “last index where it is false” is that minus one. Writing three different loop styles from memory is where errors come from.

For each solution, run the loop by hand on an array of length two, with the target below, between, equal to and above the values. If it terminates and answers correctly on those, it almost always works in general. Mention that the input must be sorted, or the condition monotonic, and say how you know it is.
