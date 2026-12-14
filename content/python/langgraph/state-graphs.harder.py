# %% [task] Harder: merging parallel updates
# Write `merge(state, updates, reducers)`: apply the updates of nodes that ran in parallel. A key with a
# reducer combines; a key without one may be written by only one node, otherwise raise `ValueError`.
# Do not change `state`.
# %% [starter]
def merge(state, updates, reducers):
    for u in updates:
        state.update(u)
    return state
# %% [solution]
def merge(state, updates, reducers):
    out, written = dict(state), set()
    for update in updates:
        for key, value in update.items():
            if key in reducers:
                out[key] = reducers[key](out[key], value) if key in out else value
            elif key in written:
                raise ValueError(f"two nodes wrote {key}")
            else:
                out[key] = value
                written.add(key)
    return out
# %% [check]
s = {"log": ["a"], "n": 1}
out = merge(s, [{"log": ["b"]}, {"log": ["c"], "n": 2}], {"log": lambda a, b: a + b})
assert out == {"log": ["a", "b", "c"], "n": 2}
assert s == {"log": ["a"], "n": 1}, "do not mutate the input"
try:
    merge(s, [{"n": 2}, {"n": 3}], {})
    raise AssertionError("conflicting writes must raise")
except ValueError:
    pass
