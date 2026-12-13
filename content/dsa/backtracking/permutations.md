## Growth

n! is 720 for n=6, 3.6 million for n=10 and 1.3×10¹² for n=15. Exhaustive permutation search is only for small n.

## Variants

- **In place by swapping:** position k takes each remaining element in turn.
- **Duplicates:** sort, and skip an element equal to the previous one that is currently unused.
- **Next permutation:** find the last rise, swap it with the next larger element to its right, and reverse the suffix.

## Beyond brute force

When the question only asks for a count or a best value, look for dynamic programming over a bitmask (n ≤ 20): O(2ⁿ·n) beats n!.
