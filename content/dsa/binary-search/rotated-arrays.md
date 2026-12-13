## Key observation

A rotation makes two sorted runs. Around any `mid`, one side lies entirely within a run, so you can test in O(1) whether the target belongs there.

## Finding the minimum

Compare `a[mid]` with `a[hi]`: if `a[mid] > a[hi]`, the minimum is right of mid; otherwise it is at mid or left.

## Duplicates

With repeated values, `a[lo] == a[mid] == a[hi]` gives no information. Shrink both ends by one; the worst case becomes O(n).
