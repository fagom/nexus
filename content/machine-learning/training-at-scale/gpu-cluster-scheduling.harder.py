# %% [task] Harder: a node fails
# Write `reschedule(nodes, jobs, failed)`: `nodes` maps name to free-or-used total GPUs, `jobs` are
# `(id, priority, gpus, node)`. After node `failed` dies, move its jobs, highest priority first, to the
# node with the least spare GPUs that still fits. Return `(placements, pending)` for the moved jobs.
# %% [starter]
def reschedule(nodes, jobs, failed):
    return {}, [j[0] for j in jobs if j[3] == failed]
# %% [solution]
def reschedule(nodes, jobs, failed):
    free = {n: total for n, total in nodes.items() if n != failed}
    for _, _, g, node in jobs:
        if node in free:
            free[node] -= g
    placed, pending = {}, []
    for job, _, g, _ in sorted((j for j in jobs if j[3] == failed), key=lambda j: -j[1]):
        fits = [(f, n) for n, f in free.items() if f >= g]
        if not fits:
            pending.append(job)
            continue
        _, node = min(fits)
        free[node] -= g
        placed[job] = node
    return placed, pending
# %% [check]
nodes = {"a": 8, "b": 8, "c": 8}
jobs = [("x", 1, 4, "a"), ("y", 9, 4, "a"), ("z", 5, 6, "b"), ("w", 5, 2, "c")]
assert reschedule(nodes, jobs, "a") == ({"y": "c"}, ["x"]), reschedule(nodes, jobs, "a")
assert reschedule({"a": 8, "b": 4, "c": 8}, [("j", 1, 4, "a")], "a") == ({"j": "b"}, []), "tightest fit"
