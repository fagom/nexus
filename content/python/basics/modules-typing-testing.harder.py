# %% [task] Harder: tests that catch bugs
# Write `test_clamp(clamp)`: assertions that pass for a correct `clamp(value, low, high)` and fail for
# every buggy one below. A correct version also raises `ValueError` when `low > high`.
# %% [starter]
def test_clamp(clamp):
    assert clamp(5, 0, 10) == 5
# %% [solution]
def test_clamp(clamp):
    assert clamp(5, 0, 10) == 5
    assert clamp(-1, 0, 10) == 0
    assert clamp(11, 0, 10) == 10
    assert clamp(3, 3, 3) == 3
    try:
        clamp(1, 5, 0)
    except ValueError:
        return
    raise AssertionError("reversed bounds must raise")
# %% [check]
def good(v, lo, hi):
    if lo > hi:
        raise ValueError
    return max(lo, min(v, hi))
def no_low(v, lo, hi):
    if lo > hi: raise ValueError
    return min(v, hi)
def no_high(v, lo, hi):
    if lo > hi: raise ValueError
    return max(lo, v)
def no_guard(v, lo, hi):
    return max(lo, min(v, hi))
def strict(v, lo, hi):
    if lo >= hi: raise ValueError
    return max(lo, min(v, hi))
test_clamp(good)
for bug in (no_low, no_high, no_guard, strict):
    try:
        test_clamp(bug)
    except Exception:
        continue
    raise AssertionError(f"your test did not catch {bug.__name__}")
