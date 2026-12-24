# %% [task] Harder: a run that is safe to repeat
# Write `run(stages, done, store)`: `stages` are `(name, deps, fn)` in any order; `fn(inputs)` receives a
# dict of dependency outputs. Skip stages already in `store`. Store a result only when its stage succeeds.
# A failing stage stops its dependants but not others; return the sorted names that did not complete.
# `done` is unused.
# %% [starter]
def run(stages, done, store):
    for name, deps, fn in stages:
        store[name] = fn({d: store[d] for d in deps})
    return []
# %% [solution]
def run(stages, done, store):
    pending = {n: (deps, fn) for n, deps, fn in stages if n not in store}
    failed = set()
    progressed = True
    while progressed:
        progressed = False
        for name, (deps, fn) in list(pending.items()):
            if all(d in store for d in deps):
                del pending[name]
                progressed = True
                try:
                    store[name] = fn({d: store[d] for d in deps})
                except Exception:
                    failed.add(name)
    return sorted(failed | set(pending))
# %% [check]
ran = []
def ok(name):
    def fn(inputs):
        ran.append(name)
        return name
    return fn
def boom(inputs):
    raise RuntimeError
store = {"load": "x"}
stages = [("eval", ["train"], ok("eval")), ("train", ["load"], boom), ("load", [], ok("load")), ("report", ["load"], ok("report"))]
assert run(stages, None, store) == ["eval", "train"]
assert ran == ["report"] and "train" not in store
stages[1] = ("train", ["load"], ok("train"))
assert run(stages, None, store) == [] and ran == ["report", "train", "eval"]
