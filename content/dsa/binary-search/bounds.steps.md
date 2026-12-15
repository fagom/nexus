## 1
The array is `[1, 3, 5, 5, 5, 8, 10, 13]` and the target is 5. Ask of each position “is this value at least 5?” and you get two F's followed by six T's. Because the answers switch only once, you can halve the range each time. Framing it as a yes-or-no question avoids most off-by-one errors.

## 2
Start with `lo = 0` and `hi = 8`, one past the end, so that “no element qualifies” is a valid result. The midpoint is 4 and `a[4] = 5` passes the test. Index 4 may be the first true position or lie after it, so keep it as the upper limit with `hi = mid` instead of returning at once.

## 3
The midpoint of `[0, 4)` is 2, and `a[2] = 5` also passes. Again the boundary is here or earlier. Returning at the first match, as textbook binary search does, could have handed back index 4, the last of the 5s. Continuing until the range is empty is what guarantees the first occurrence.

## 4
`mid = 1` holds 3, which fails the test, so neither it nor anything before it can be the boundary: `lo = mid + 1`. The plus one matters. With `lo = mid`, a range of two elements would repeat the same midpoint forever. Pair `hi = mid` with `lo = mid + 1` and the loop always shrinks.

## 5
`lo` and `hi` meet at 2, after three probes of an eight-element array. It takes O(log n) steps: about 20 for a million items. Check that `lo < n` and `a[lo] == t` before claiming the value was found. Python's `bisect_left` is this loop, and `bisect_right` uses `>` instead of `≥`.
