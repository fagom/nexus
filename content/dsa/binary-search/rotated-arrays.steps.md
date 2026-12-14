## 1
The array `[8, 10, 13, 1, 3, 5, 6]` was sorted and then rotated, so it has one drop, from 13 to 1. Ordinary binary search would go the wrong way. But the drop can sit on only one side of the midpoint, so the other side is a normal sorted range whose two ends tell you exactly which values it holds.

## 2
The midpoint is index 3, holding 1. Since `a[mid] ≤ a[hi]`, the right half from 1 to 6 is sorted. The target 3 satisfies `1 < 3 ≤ 6`, so it must be there, and `lo` becomes 4. Only the sorted half can be trusted for a range test; never reason about the half containing the drop.

## 3
Now the range is indices 4 to 6, with 5 at the midpoint. `a[lo] = 3 ≤ a[mid] = 5`, so the left part is sorted and contains 3. Move `hi` to 4. Use `≤` when comparing `a[lo]` with `a[mid]`: in a two-element range they are the same element, and a strict `<` picks the wrong side.

## 4
`a[4] = 3`, found in three probes. The cost stays O(log n). If duplicates are allowed, `a[lo] == a[mid] == a[hi]` hides which half is sorted; you can only shrink both ends by one, and the worst case becomes O(n). Saying that unprompted is a strong signal in an interview.
