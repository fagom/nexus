## Operations and their costs

| Operation | Cost |
|---|---|
| read / write by index | O(1) |
| append at the end | O(1) amortised |
| insert / delete in the middle | O(n) |
| search unsorted | O(n) |
| search sorted | O(log n) |

## Why arrays are fast in practice

Neighbouring elements share a cache line, so a linear scan is far faster than following pointers through a linked list with the same Big-O.

## Language notes

- **Python:** slicing `a[1:]` copies. `insert(0, x)` and `pop(0)` are O(n); use `collections.deque`.
- **Go:** a slice is a view (pointer, length, capacity). Two slices can share one backing array, so `append` may or may not affect the other. Use `copy` or `slices.Clone` when you need your own.
- **Java:** `int[]` is fixed-size; `ArrayList<Integer>` boxes each value, which costs memory and time.
