## Real costs and memory

Still logarithmic with constant space. Many duplicates can force linear time, since you cannot tell which half is ordered.

## Where it is used

Rarely as such. It trains the general skill of finding a property that discards half the space, as when searching a ring buffer of time-ordered records.

## A worked example

Search in a rotated sorted array with distinct values:

```python
def search(a, x):
    lo, hi = 0, len(a) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if a[mid] == x:
            return mid
        if a[lo] <= a[mid]:                 # left half is sorted
            if a[lo] <= x < a[mid]: hi = mid - 1
            else: lo = mid + 1
        else:                               # right half is sorted
            if a[mid] < x <= a[hi]: lo = mid + 1
            else: hi = mid - 1
    return -1
```

In `[6, 7, 1, 2, 3, 4, 5]` looking for 7: the middle is 2, and since 6 is greater than 2 the right half is the sorted one. 7 does not lie between 2 and 5, so we go left and find it.

The observation is that cutting a rotated array anywhere leaves at least one half in order. An ordered half can be tested by its two ends, which tells us whether to keep it or discard it.

To find the minimum, compare with the right end: if `a[mid] > a[hi]`, the drop is to the right, so `lo = mid + 1`, otherwise `hi = mid`. The index of the minimum is also the number of positions the array was rotated.

## Common mistakes

- Using `<` instead of `<=` in `a[lo] <= a[mid]`, which fails when two elements remain.
- Getting the range tests inclusive at the wrong end, since `a[mid]` has already been checked.
- Comparing with `a[lo]` when finding the minimum, which fails on an array that is not rotated.
- Ignoring duplicates.

## What interviewers probe

The standard follow-up is duplicates. In `[1, 1, 1, 0, 1]` the two ends and the middle can be equal, so you cannot tell which half is sorted. The safe move is to shrink both ends by one, which makes the worst case O(n). Saying that, with the example, matters more than code.

You may also be asked for a two-step version: find the pivot, then binary search the correct part. It is longer and easier to verify, and it is fine to choose it if you explain the choice.

## Check yourself

**Where does a rotated array occur in practice?** A ring buffer of timestamps is one: after wrapping, it is sorted but starts in the middle.

**How would you find a peak in an unsorted array?** Move towards the larger neighbour; some peak must lie on that side, which again halves the range.

## Practice problems

1. **Find the minimum in a rotated array.** Compare the middle with the right end.
2. **Search in a rotated array.** Decide which half is ordered, then whether the target is inside it.
3. **Find the rotation count.** It is the index of the minimum.
4. **The same with duplicates.** When `a[lo]`, `a[mid]` and `a[hi]` are equal, move both ends in by one.
5. **Peak element.** Compare `a[mid]` with `a[mid + 1]` and walk uphill.
6. **Search a mountain array.** Find the peak, search the rising side, then the falling side with the comparison reversed.
7. **Single element in a sorted array of pairs.** Before the single element, pairs start at even indexes; after it, at odd ones. Check the parity at the middle.

All of these binary search something other than a fully sorted array. What they share is a test that tells you which side the answer must be on. Find that test first and say why the discarded half cannot contain the answer.

Test arrays of one and two elements, a rotation of zero and a rotation that puts the minimum last. Those four positions of the pivot are where boundary mistakes appear. When you state complexity, add that duplicates remove the logarithmic guarantee, and give the all-equal array as the reason.

## Before you move on

Draw the rotated array as two rising slopes. Every decision is about which slope the middle element is on and whether the target can be on the same one. The picture is easier to reconstruct under pressure than the four comparisons.
