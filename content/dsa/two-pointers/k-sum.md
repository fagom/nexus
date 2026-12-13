## Reduction

`a + b + c = 0` is the same as, for each `a`, finding a pair with sum `−a` in the part after it. That is n rounds of an O(n) scan: **O(n²)** total.

## Duplicates

1. Skip a first element equal to the previous one.
2. After a match, advance past equal values.

This beats collecting into a set, which costs memory and hides whether you understand where duplicates come from.

## k-sum

Recurse: fix one element and solve (k−1)-sum on the rest, down to 2-sum with two pointers. Cost O(n^(k−1)). For 4-sum, pairing sums in a hash map gives O(n²) at the price of more memory and messier de-duplication.
