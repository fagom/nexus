## Quadratic version

`dp[i] = 1 + max(dp[j] for j < i if a[j] < a[i])`. Simple, and fine for n ≤ 5,000.

## Faster version

`tails` stays sorted, so each element is placed with a binary search: **O(n log n)**.

For **non-decreasing** subsequences use the upper bound instead of the lower bound.

## Disguises

Nesting envelopes (sort by width ascending, height descending, then LIS on height), and the fewest removals to make an array increasing.
