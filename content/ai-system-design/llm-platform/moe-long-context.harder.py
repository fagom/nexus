# %% [task] Harder: an overloaded expert
# Write `route(scores, capacity)`: for each token (row of scores) in order choose the best expert with room
# left; return the expert per token, or `-1` when all are full.
# %% [starter]
import numpy as np

def route(scores, capacity):
    return np.asarray(scores).argmax(axis=1).tolist()
# %% [solution]
import numpy as np

def route(scores, capacity):
    scores = np.asarray(scores)
    load, out = [0] * scores.shape[1], []
    for row in scores:
        for expert in np.argsort(-row, kind="stable"):
            if load[expert] < capacity:
                load[expert] += 1
                out.append(int(expert))
                break
        else:
            out.append(-1)
    return out
# %% [check]
s = [[0.9, 0.5, 0.1], [0.9, 0.2, 0.5], [0.9, 0.8, 0.1], [0.9, 0.8, 0.7]]
assert route(s, 1) == [0, 2, 1, -1], route(s, 1)
assert route(s, 4) == [0, 0, 0, 0]
