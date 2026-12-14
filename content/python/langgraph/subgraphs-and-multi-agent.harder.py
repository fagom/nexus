# %% [task] Harder: fan out, survive one failure
# Write `supervise(tasks, workers, budget)`: `tasks` are `(kind, payload)`; `workers[kind](payload)`
# returns `(result, cost)`. Run in order, stop starting work once spent cost reaches `budget`. Return
# `{"results": [...], "failed": [...], "skipped": [...]}` with payloads in `failed` and `skipped`.
# %% [starter]
def supervise(tasks, workers, budget):
    return {"results": [workers[k](p)[0] for k, p in tasks], "failed": [], "skipped": []}
# %% [solution]
def supervise(tasks, workers, budget):
    out, spent = {"results": [], "failed": [], "skipped": []}, 0
    for kind, payload in tasks:
        if spent >= budget:
            out["skipped"].append(payload)
            continue
        try:
            result, cost = workers[kind](payload)
        except Exception:
            out["failed"].append(payload)
            continue
        spent += cost
        out["results"].append(result)
    return out
# %% [check]
workers = {"up": lambda p: (p.upper(), 5), "bad": lambda p: 1 / 0}
out = supervise([("up", "a"), ("bad", "b"), ("nobody", "c"), ("up", "d"), ("up", "e")], workers, 10)
assert out == {"results": ["A", "D"], "failed": ["b", "c"], "skipped": ["e"]}, out
