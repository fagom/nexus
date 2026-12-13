# %% [lab] 25 | Hints and tests
# %%
def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))

clamp.__annotations__
# %%
def test_clamp():
    assert clamp(5, 0, 3) == 3
    assert clamp(-1, 0, 3) == 0
    assert clamp(2, 0, 3) == 2

test_clamp()
print("ok")
# %% [task] Make the tests pass
# Write `chunks(items: list, size: int) -> list[list]` splitting a list into pieces of `size` (the last may
# be shorter). A size below 1 raises `ValueError`.
# %% [starter]
def chunks(items: list, size: int) -> list[list]:
    return [items]
# %% [solution]
def chunks(items: list, size: int) -> list[list]:
    if size < 1:
        raise ValueError("size must be positive")
    return [items[i:i + size] for i in range(0, len(items), size)]
# %% [check]
assert chunks([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]
assert chunks([], 3) == [], "No items means no chunks"
try:
    chunks([1], 0)
except ValueError:
    pass
else:
    raise AssertionError("size 0 should raise ValueError")
