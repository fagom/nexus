## 1
An array of four numbers occupies four neighbouring slots. Index i is found by arithmetic, with no searching, so `a[2]` and `a[2000000]` cost the same. Neighbouring memory also loads into the CPU cache together, which is why scanning an array is often many times faster than following a linked list.

## 2
Inserting 7 at index 1 of `[5, 2, 9, 4]` moves 4, 9 and 2 each one slot to the right first. Inserting at the front of a million items moves a million values. Python's `list.insert(0, x)` does exactly this, so use `collections.deque` when you add at the front.

## 3
Deleting index 1 slides 9 and 4 left so there is no gap. That is O(n) in general, while `pop()` at the end moves nothing. A loop that repeatedly removes from the front of a list is quietly O(n²), a frequent cause of slow solutions.

## 4
Growing by doubling means copies happen at sizes 1, 2, 4, 8 and so on, which add up to fewer than 2n for n appends. So each append costs constant time on average, called amortised O(1). If you know the final size, allocate it once and skip the copies.

## 5
To remove index 1 without shifting, copy the last element over it and pop the end: `a[i] = a[-1]; a.pop()`. It is O(1) but changes the order. Game loops and randomised sets use this trick, together with a map from value to index.
