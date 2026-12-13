# %% [lab] 50 | Project: a serving simulator
# Put scheduling, memory and latency together. All numbers are simulated.
# %%
import random
import numpy as np

rng = random.Random(0)
# (arrival step, output tokens, kv blocks needed)
requests = [(i * 2, rng.choice([8, 16, 80]), rng.choice([1, 2, 4])) for i in range(60)]
requests[:5]
# %% [task] A continuous batcher with a memory limit
# Write `serve(requests, slots, blocks)` returning the finish step of each request. Each step: admit waiting
# requests **in arrival order** while a slot is free and their blocks fit (stop at the first that does not),
# then generate one token for every running request. A request finishes on the step it produces its last token.
# Steps are numbered from 0.
# %% [starter]
def serve(requests, slots, blocks):
    return [a + n - 1 for a, n, _ in requests]
# %% [solution]
def serve(requests, slots, blocks):
    finish = [None] * len(requests)
    waiting, running, free, step, nxt = [], {}, blocks, 0, 0
    while nxt < len(requests) or waiting or running:
        while nxt < len(requests) and requests[nxt][0] <= step:
            waiting.append(nxt)
            nxt += 1
        while waiting and len(running) < slots and requests[waiting[0]][2] <= free:
            i = waiting.pop(0)
            running[i] = requests[i][1]
            free -= requests[i][2]
        for i in list(running):
            running[i] -= 1
            if running[i] == 0:
                finish[i] = step
                free += requests[i][2]
                del running[i]
        step += 1
    return finish
# %% [check]
assert serve([(0, 3, 1), (0, 2, 1)], 2, 4) == [2, 1]
assert serve([(0, 3, 4), (0, 2, 1)], 2, 4) == [2, 4], "The second must wait for memory"
assert serve([(0, 2, 1), (5, 1, 1)], 1, 1) == [1, 5]
# %% [task] Report latency
# Write `report(requests, finish)` returning `{"p50": ..., "p95": ..., "tokens_per_step": ...}` where latency
# is `finish - arrival + 1` and throughput is total tokens over the steps from 0 to the last finish.
# %% [starter]
def report(requests, finish):
    return {}
# %% [solution]
def report(requests, finish):
    lat = [f - a + 1 for f, (a, _, _) in zip(finish, requests)]
    return {"p50": float(np.percentile(lat, 50)), "p95": float(np.percentile(lat, 95)),
            "tokens_per_step": sum(n for _, n, _ in requests) / (max(finish) + 1)}
# %% [check]
r = report([(0, 2, 1), (1, 2, 1)], [1, 4])
assert r["p50"] == 3 and abs(r["tokens_per_step"] - 0.8) < 1e-9, r
# %% [md]
# Now find the knob that matters: change slots and memory and compare.
# %%
for slots, blocks in [(4, 16), (16, 16), (16, 64)]:
    print(slots, blocks, report(requests, serve(requests, slots, blocks)))
