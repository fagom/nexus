# %% [task] Harder: resume after a crash
# Write `run(steps, journal, effects)`: each step is `(id, fn)`. Skip ids already `"done"` in `journal`,
# reusing their result. Mark `"started"` before calling `fn()`. An id left `"started"` from a previous run
# must not be repeated: raise `RuntimeError` naming it. Return results by id. `effects` is unused.
# %% [starter]
def run(steps, journal, effects=None):
    return {i: fn() for i, fn in steps}
# %% [solution]
def run(steps, journal, effects=None):
    out = {}
    for i, fn in steps:
        entry = journal.get(i)
        if entry and entry["state"] == "started":
            raise RuntimeError(f"step {i} may have run; check before retrying")
        if not entry:
            journal[i] = {"state": "started"}
            journal[i] = {"state": "done", "result": fn()}
        out[i] = journal[i]["result"]
    return out
# %% [check]
ran = []
def step(name, fail=False):
    def fn():
        ran.append(name)
        if fail:
            raise KeyboardInterrupt
        return name.upper()
    return name, fn
journal = {}
try:
    run([step("a"), step("pay", fail=True)], journal)
except KeyboardInterrupt:
    pass
try:
    run([step("a"), step("pay")], journal)
    raise AssertionError("an unfinished payment must not be repeated")
except RuntimeError as e:
    assert "pay" in str(e)
assert ran == ["a", "pay"]
journal["pay"] = {"state": "done", "result": "OK"}
assert run([step("a"), step("pay"), step("z")], journal) == {"a": "A", "pay": "OK", "z": "Z"} and ran == ["a", "pay", "z"]
