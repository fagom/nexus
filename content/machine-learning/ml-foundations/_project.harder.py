# %% [task] Harder: choose a threshold with real costs
# Write `best_threshold(labels, scores, fp_cost, fn_cost)`: the threshold (predict spam when score >=
# threshold) with the lowest total cost, choosing among the distinct scores and infinity; ties go to the
# higher threshold.
# %% [starter]
def best_threshold(labels, scores, fp_cost, fn_cost):
    return 0.5
# %% [solution]
def best_threshold(labels, scores, fp_cost, fn_cost):
    def cost(t):
        return sum(fp_cost if s >= t and not y else fn_cost if s < t and y else 0 for y, s in zip(labels, scores))
    return min(sorted(set(scores), reverse=True) + [float("inf")], key=lambda t: (cost(t), -t))
# %% [check]
y = [0, 0, 1, 0, 1, 1]
s = [0.1, 0.4, 0.45, 0.6, 0.7, 0.9]
assert best_threshold(y, s, 1, 10) == 0.45, "missing spam is dear"
assert best_threshold(y, s, 10, 1) == 0.7, "losing real mail is dear"
assert best_threshold([0, 0], [0.2, 0.3], 1, 1) == float("inf")
