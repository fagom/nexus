# %% [task] Harder: quotas per tenant and a priority lane
# Write `admit(requests, quota, capacity)`: requests are `(id, tenant, tokens, interactive)`. Consider
# interactive ones first, then the rest, each in order. Admit while the tenant stays within `quota` and the
# total within `capacity`. Return admitted ids.
# %% [starter]
def admit(requests, quota, capacity):
    return [r[0] for r in requests]
# %% [solution]
def admit(requests, quota, capacity):
    used, total, out = {}, 0, []
    for rid, tenant, tokens, _ in sorted(requests, key=lambda r: not r[3]):
        if used.get(tenant, 0) + tokens <= quota and total + tokens <= capacity:
            used[tenant] = used.get(tenant, 0) + tokens
            total += tokens
            out.append(rid)
    return out
# %% [check]
reqs = [(1, "a", 60, False), (2, "a", 60, True), (3, "b", 50, False), (4, "c", 500, True), (5, "b", 30, True), (6, "a", 30, True)]
assert admit(reqs, 100, 150) == [2, 5, 6], admit(reqs, 100, 150)
assert admit(reqs, 100, 1000) == [2, 5, 6, 3]
