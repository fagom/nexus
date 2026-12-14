# %% [task] Harder: admit only what fits
# Write `simulate(requests, capacity)`: each is `(id, prompt, output)` tokens needing `prompt + output` of
# cache while running. Each step every running request produces one token. Admit in arrival order while it
# fits; reject any larger than capacity. Return `(finish_order, rejected)`.
# %% [starter]
def simulate(requests, capacity):
    return [r[0] for r in requests], []
# %% [solution]
def simulate(requests, capacity):
    rejected = [r[0] for r in requests if r[1] + r[2] > capacity]
    queue = [r for r in requests if r[1] + r[2] <= capacity]
    running, done, used = [], [], 0
    while queue or running:
        while queue and used + queue[0][1] + queue[0][2] <= capacity:
            i, p, o = queue.pop(0)
            running.append([i, p + o, o])
            used += p + o
        for r in running:
            r[2] -= 1
        for r in [r for r in running if r[2] <= 0]:
            running.remove(r)
            used -= r[1]
            done.append(r[0])
    return done, rejected
# %% [check]
reqs = [("a", 50, 5), ("b", 40, 2), ("huge", 200, 1), ("c", 30, 1), ("d", 1, 1)]
assert simulate(reqs, 100) == (["b", "c", "d", "a"], ["huge"]), simulate(reqs, 100)
