# %% [task] Harder: when does it stop paying?
# Write `speedup(accept, draft_len, draft_cost)`: a draft token costs `draft_cost` target steps; each
# round costs one target step plus `draft_len` draft tokens and yields the accepted prefix plus one token.
# With independent acceptance probability `accept`, return the expected tokens per target step. Raise
# `ValueError` for `accept` outside 0 to 1.
# %% [starter]
def speedup(accept, draft_len, draft_cost):
    return draft_len * accept
# %% [solution]
def speedup(accept, draft_len, draft_cost):
    if not 0 <= accept <= 1:
        raise ValueError("accept")
    expected = sum(accept**i for i in range(1, draft_len + 1)) + 1
    return expected / (1 + draft_len * draft_cost)
# %% [check]
assert abs(speedup(0.0, 4, 0.1) - 1 / 1.4) < 1e-9, "a useless draft makes it slower"
assert abs(speedup(1.0, 4, 0.0) - 5) < 1e-9
assert abs(speedup(0.5, 2, 0.1) - 1.75 / 1.2) < 1e-9
try:
    speedup(1.5, 1, 0)
    raise AssertionError("bad probability")
except ValueError:
    pass
