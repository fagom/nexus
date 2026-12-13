## Template

```
for r in range(n):
    add(a[r])
    while window is invalid:      # longest: shrink until valid
        remove(a[l]); l += 1
    best = max(best, r - l + 1)
```

For **shortest** windows, flip it: `while window is valid: record; remove(a[l]); l += 1`.

## Why O(n)

The inner `while` looks quadratic, but `l` only moves forward and at most n times across the whole run.

## When it applies

The condition must be **monotonic**: growing a window can only make it more invalid (for longest) or more valid (for shortest). With negative numbers, sums are not monotonic, so use prefix sums instead.
