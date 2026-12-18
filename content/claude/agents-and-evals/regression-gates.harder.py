# %% [task] Harder: Find the flaky cases
# Write `stable_results(runs)`. `runs` is a list of dicts from case id to a boolean, one per repeated run. For every id in any run return `(status, rate)` where the rate is passes over runs that include that id (rounded to 3 decimals) and
# the status is `"pass"` when the rate is 1.0, `"fail"` when it is 0.0, and `"flaky"` otherwise. Return a dict sorted by id.
# %% [starter]
def stable_results(runs):
    return {}
# %% [hint]
# Collect the booleans per id in a dict of lists.
# %% [solution]
def stable_results(runs):
    seen = {}
    for run in runs:
        for i, ok in run.items():
            seen.setdefault(i, []).append(bool(ok))
    out = {}
    for i in sorted(seen):
        rate = round(sum(seen[i]) / len(seen[i]), 3)
        out[i] = ("pass" if rate == 1.0 else "fail" if rate == 0.0 else "flaky", rate)
    return out
# %% [check]
runs = [{"a": True, "b": False, "c": True}, {"a": True, "b": False, "c": False}, {"a": True, "b": False, "c": True}]
got = stable_results(runs)
assert got == {"a": ("pass", 1.0), "b": ("fail", 0.0), "c": ("flaky", 0.667)}, got
assert list(got) == ["a", "b", "c"]
assert stable_results([{"x": True}, {"y": False}]) == {"x": ("pass", 1.0), "y": ("fail", 0.0)}
assert stable_results([]) == {}
