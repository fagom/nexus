## What Big-O measures

Big-O describes how the work (or memory) grows as the input grows, ignoring constant factors and smaller terms. `3n² + 10n + 5` is O(n²), because for large n the square dominates.

| Class | Typical source | n = 1,000,000 |
|---|---|---|
| O(1) | index, hash lookup | 1 |
| O(log n) | halving, balanced trees | 20 |
| O(n) | one pass | 10⁶ |
| O(n log n) | sorting, heap operations per item | 2×10⁷ |
| O(n²) | all pairs | 10¹² (too slow) |

## Reading it off code

- Sequential loops **add**; nested loops **multiply**.
- A loop that halves or doubles its variable is logarithmic.
- For recursion, count calls × work per call. Two recursive calls per level and depth n gives O(2ⁿ).
- Watch hidden costs: slicing, string concatenation in a loop, `x in list`, and `list.pop(0)` are all O(n).

## Amortised cost

Appending to a dynamic array is occasionally O(n) when it resizes, but the average over many appends is O(1). The same argument shows why a sliding window with two nested loops can be O(n): each pointer only moves forward.
