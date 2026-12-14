# %% [task] Harder: is the difference noise?
# Write `flaky(runs)`: `runs` maps case id to a list of pass booleans from repeated runs. Return
# `(rate, unstable)`: mean of per-case pass rates and the sorted ids that neither always pass nor always
# fail. Raise `ValueError` for a case with no runs.
# %% [starter]
def flaky(runs):
    return sum(r[0] for r in runs.values()) / len(runs), []
# %% [solution]
def flaky(runs):
    if not runs or any(not r for r in runs.values()):
        raise ValueError("no runs")
    rate = sum(sum(r) / len(r) for r in runs.values()) / len(runs)
    return rate, sorted(i for i, r in runs.items() if 0 < sum(r) < len(r))
# %% [check]
assert flaky({"a": [True, True], "b": [True, False], "c": [False], "d": [False, True, True, True]}) == ((1 + 0.5 + 0 + 0.75) / 4, ["b", "d"])
for bad in ({}, {"a": []}):
    try:
        flaky(bad)
        raise AssertionError(bad)
    except ValueError:
        pass
