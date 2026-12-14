# %% [task] Harder: one tenant must not starve the others
# Write `fair_order(queue)`: `queue` is `(tenant, request_id)` in arrival order. Serve tenants round-robin
# in order of first appearance, each tenant's requests in arrival order. Return the ids.
# %% [starter]
def fair_order(queue):
    return [r for _, r in queue]
# %% [solution]
def fair_order(queue):
    lines = {}
    for tenant, request in queue:
        lines.setdefault(tenant, []).append(request)
    out, turn = [], 0
    while len(out) < len(queue):
        out += [line[turn] for line in lines.values() if turn < len(line)]
        turn += 1
    return out
# %% [check]
q = [("a", 1), ("a", 2), ("a", 3), ("b", 4), ("a", 5), ("c", 6), ("b", 7)]
assert fair_order(q) == [1, 4, 6, 2, 7, 3, 5]
assert fair_order([]) == []
