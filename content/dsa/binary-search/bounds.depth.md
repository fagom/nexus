## Real costs and memory

`O(log n)` steps, each likely a cache miss on large arrays; layouts such as B-trees do better on disk and memory. Computing the midpoint as `(lo + hi) / 2` can overflow in fixed-width integers. Off-by-one errors are the usual bug, so state the invariant.

## Where it is used

Database index lookups, finding the commit that introduced a bug (`git bisect`), version and time-range lookups.
