# %% [task] Harder: a release gate
# Write `gate(before, after, critical)`: dicts of case id to pass/fail. Ship only if the pass rate does not
# drop by more than 0.02, no critical case fails, and `after` covers every case in `before`. Return
# `(ship, broken_ids)` with ids that passed before and fail now, sorted.
# %% [starter]
def gate(before, after, critical):
    return sum(after.values()) >= sum(before.values()), []
# %% [solution]
def gate(before, after, critical):
    broken = sorted(i for i, ok in before.items() if ok and not after.get(i))
    if not before or set(before) - set(after):
        return False, broken
    drop = sum(before.values()) / len(before) - sum(after[i] for i in before) / len(before)
    return drop <= 0.02 and all(after.get(i) for i in critical), broken
# %% [check]
b = {f"c{i}": i < 90 for i in range(100)}
assert gate(b, dict(b), ["c0"]) == (True, [])
a = dict(b, c0=False, c95=True)
assert gate(b, a, []) == (True, ["c0"]), "same rate, but report what broke"
assert gate(b, a, ["c0"])[0] is False
assert gate(b, {k: v for k, v in b.items() if k != "c99"}, [])[0] is False
assert gate(b, dict(b, c1=False, c2=False, c3=False), [])[0] is False
