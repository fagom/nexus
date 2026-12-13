## The invariant

**Everything before `write` is correct and final.** `read` scans every element once and decides whether it joins that prefix.

## Family of problems

- Remove duplicates or a given value.
- Move zeroes to the end while keeping order (write non-zeroes, then fill).
- Partition for quicksort.
- **Three-way partition** (Dutch national flag): pointers `low`, `mid`, `high` sort an array of 0s, 1s and 2s in one pass.

## Cost

O(n) time, O(1) space. It is stable when you only copy forward, and not stable when you swap from the far end.
