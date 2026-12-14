# %% [task] Harder: route the hard cases to the teacher
# Write `route(probabilities, threshold, budget)`: `probabilities` are the student's per-class
# probabilities for each request. Send to the teacher those whose top probability is below `threshold`,
# least confident first, at most `budget` of them. Return the sorted indices.
# %% [starter]
def route(probabilities, threshold, budget):
    return [i for i, p in enumerate(probabilities) if max(p) < threshold]
# %% [solution]
def route(probabilities, threshold, budget):
    unsure = sorted((max(p), i) for i, p in enumerate(probabilities) if max(p) < threshold)
    return sorted(i for _, i in unsure[:budget])
# %% [check]
p = [[0.9, 0.1], [0.5, 0.5], [0.6, 0.4], [0.55, 0.45]]
assert route(p, 0.8, 10) == [1, 2, 3]
assert route(p, 0.8, 2) == [1, 3], "the least confident first"
assert route(p, 0.8, 0) == [] and route([], 0.8, 5) == []
