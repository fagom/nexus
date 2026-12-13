## The comparison

| Sort | Time | Extra space | Stable |
|---|---|---|---|
| Merge | O(n log n) | O(n) | yes |
| Quick | O(n log n) average, O(n²) worst | O(log n) | no |
| Heap | O(n log n) | O(1) | no |
| Counting | O(n + k) | O(k) | can be |

Comparison sorts cannot beat O(n log n): there are n! orderings and each comparison only halves the possibilities.

## In practice

Use the library. Python and Java (for objects) use Timsort, which is stable and fast on partly sorted data; Go uses a pattern-defeating quicksort. Learn to sort by a key, for example `intervals.sort(key=lambda x: x[0])` or `slices.SortFunc`.

## Sorting as a first step

Once data is sorted, duplicates are adjacent, two pointers work, binary search works, and overlapping intervals become neighbours. If O(n log n) fits the limits, ask whether sorting makes the rest trivial.
