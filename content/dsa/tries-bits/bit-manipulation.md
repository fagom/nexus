## XOR

`a ^ a = 0`, `a ^ 0 = a`, and it commutes. So XOR of a list leaves the value that appears an odd number of times. XOR of `0..n` with an array missing one number gives the missing one.

## Masks

Bit i says whether item i is chosen. Looping `0 .. 2ⁿ−1` enumerates subsets, and DP over masks solves small assignment and travelling problems.

## Language notes

Python integers are unbounded, so mask to 32 bits to imitate overflow. Java has `>>>` for unsigned shift. In systems, the same ideas appear as feature flags, permission bits and Bloom filters.
