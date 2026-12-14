# %% [task] Harder: block a regression in any slice
# Write `release(before, after, max_drop)`: each maps slice name to `(passed, total)`. Return the sorted
# slices that block release: missing in `after`, having no cases, or whose pass rate dropped by more than
# `max_drop`.
# %% [starter]
def release(before, after, max_drop):
    a = sum(p for p, _ in after.values()) / sum(t for _, t in after.values())
    b = sum(p for p, _ in before.values()) / sum(t for _, t in before.values())
    return [] if a >= b - max_drop else ["overall"]
# %% [solution]
def release(before, after, max_drop):
    blocked = []
    for name, (passed, total) in before.items():
        new_passed, new_total = after.get(name, (0, 0))
        if not new_total or passed / total - new_passed / new_total > max_drop:
            blocked.append(name)
    return sorted(blocked)
# %% [check]
b = {"maths": (80, 100), "safety": (99, 100), "french": (8, 10), "code": (5, 10)}
a = {"maths": (99, 100), "safety": (90, 100), "french": (0, 0)}
assert release(b, a, 0.02) == ["code", "french", "safety"], release(b, a, 0.02)
assert release(b, b, 0.0) == []
