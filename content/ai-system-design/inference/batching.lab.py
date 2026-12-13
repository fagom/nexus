# %% [lab] 35 | Static versus continuous batching
# A simulation: one step generates one token for every request in the batch.
# %%
import random

rng = random.Random(0)
lengths = [rng.choice([10, 20, 200]) for _ in range(40)]
sum(lengths)
# %% [task] Simulate both schedulers
# Write `static(lengths, slots)`: requests are taken in order in groups of `slots`; a group finishes when
# its longest does. Write `continuous(lengths, slots)`: a finished slot is refilled at once. Both return the
# total number of steps.
# %% [starter]
def static(lengths, slots):
    return sum(lengths)

def continuous(lengths, slots):
    return sum(lengths)
# %% [solution]
def static(lengths, slots):
    return sum(max(lengths[i:i + slots]) for i in range(0, len(lengths), slots))

def continuous(lengths, slots):
    queue, running, steps = list(lengths), [], 0
    while queue or running:
        while queue and len(running) < slots:
            running.append(queue.pop(0))
        steps += 1
        running = [r - 1 for r in running if r > 1]
    return steps
# %% [check]
assert static([5, 1, 1, 1], 2) == 6 and continuous([5, 1, 1, 1], 2) == 5
assert continuous([3, 3], 1) == 6
assert continuous(lengths, 8) < static(lengths, 8) * 0.8, "Continuous batching should be clearly better"
assert continuous(lengths, 8) >= sum(lengths) / 8
