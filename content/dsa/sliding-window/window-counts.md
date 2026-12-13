## The bookkeeping

- `need[c]` starts as the count of c in the target. It goes **negative** when the window has a surplus.
- `missing` counts target characters not yet covered. The window is valid when it is 0, so you never compare whole maps.

## Flow

Extend right until valid, trim surplus from the left, record, then drop one needed character and continue.

## Variants

Find all anagrams or check for a permutation: a fixed window of length `len(t)` where `missing == 0` means a match. Longest repeating character replacement: a window is valid while `length − most frequent count ≤ k`.
