# %% [lab] 40 | Size a fleet in tokens
# Made-up figures for practice.
# %%
models = {"small": {"input_tps": 40_000, "output_tps": 8_000}, "large": {"input_tps": 10_000, "output_tps": 2_000}}
demand = {"small": (50, 2000, 300), "large": (20, 8000, 600)}    # requests/s, input tokens, output tokens
demand
# %% [task] Replicas and routing
# A replica can use a fraction of each capacity at once, so a request mix needs
# `input_rate/input_tps + output_rate/output_tps` replicas. Write `replicas(model, headroom=0.7)` rounded up
# after dividing by `headroom`, and `route(prefix_hash, loads)`: the replica `prefix_hash % len(loads)`
# unless its load exceeds the minimum load by more than 2, then the least loaded (lowest index on a tie).
# %% [starter]
def replicas(model, headroom=0.7):
    return 1

def route(prefix_hash, loads):
    return 0
# %% [solution]
import math

def replicas(model, headroom=0.7):
    rps, inp, out = demand[model]
    m = models[model]
    return math.ceil((rps * inp / m["input_tps"] + rps * out / m["output_tps"]) / headroom)

def route(prefix_hash, loads):
    home = prefix_hash % len(loads)
    return home if loads[home] - min(loads) <= 2 else loads.index(min(loads))
# %% [check]
assert replicas("small") == 7 and replicas("large") == 32, (replicas("small"), replicas("large"))
assert replicas("small", 1.0) == 5
assert route(7, [1, 2, 0]) == 1, "Load 2 above the minimum is still acceptable"
assert route(4, [0, 2, 0]) == 1, "Stay on the cache-warm replica while it is not too busy"
assert route(4, [0, 5, 0]) == 0, "Spill to the least loaded when it is"
