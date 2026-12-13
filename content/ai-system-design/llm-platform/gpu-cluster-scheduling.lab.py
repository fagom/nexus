# %% [lab] 45 | Gang scheduling with priorities
# %%
jobs = [{"name": "train", "gpus": 8, "priority": 1}, {"name": "eval", "gpus": 2, "priority": 2},
        {"name": "serve", "gpus": 4, "priority": 3}]
jobs
# %% [task] All or nothing, with preemption
# Write `schedule(total, running, job)` where `running` is a list of job dicts. Return
# `(started: bool, preempted: list of names)`. A job needs all its GPUs at once. If free GPUs are not enough,
# preempt **lower** priority jobs, lowest first, only as many as needed; if that still is not enough,
# preempt nothing.
# %% [starter]
def schedule(total, running, job):
    return True, []
# %% [solution]
def schedule(total, running, job):
    free = total - sum(j["gpus"] for j in running)
    victims = []
    for j in sorted(running, key=lambda j: j["priority"]):
        if free >= job["gpus"]:
            break
        if j["priority"] < job["priority"]:
            victims.append(j["name"])
            free += j["gpus"]
    return (True, victims) if free >= job["gpus"] else (False, [])
# %% [check]
train, ev, serve = jobs
assert schedule(16, [train], ev) == (True, [])
assert schedule(10, [train, ev], serve) == (True, ["train"])
assert schedule(10, [serve, ev], train) == (False, []), "Never preempt higher priority"
assert schedule(12, [train, ev], {"name": "big", "gpus": 20, "priority": 9}) == (False, []), "Do not preempt for a job that cannot fit"
