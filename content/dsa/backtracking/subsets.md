## Template

```
def go(state):
    if complete(state): record(copy of state); return
    for choice in choices(state):
        apply(choice)
        go(state)
        undo(choice)
```

## Key decisions

- **`start` index** stops the same combination appearing in different orders.
- Recurse with `i + 1` to use each element once, or `i` to reuse it.
- **Duplicates:** sort, then skip `a[i] == a[i-1]` when `i > start`.
- **Copy** when you record; the working list keeps changing.

## Pruning

Stop a branch as soon as it cannot succeed, for example when the remaining target is smaller than the next (sorted) candidate.
