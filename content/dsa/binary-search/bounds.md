## One template

Search the half-open range `[lo, hi)` for the first index where `pred(i)` is true. Invariant: everything before `lo` is false and everything from `hi` on is true. When they meet, that is the answer; `n` means "never true".

## Why this form

- `hi = mid` and `lo = mid + 1` always shrink the range, so it cannot loop forever.
- `mid = lo + (hi - lo) // 2` avoids overflow in fixed-width integers.

## Libraries

Python `bisect_left` / `bisect_right`, Go `slices.BinarySearch` and `sort.Search`, Java `Arrays.binarySearch` (which returns *some* match, not necessarily the first).
