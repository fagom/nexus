# %% [task] Harder: a missing prediction
# Write `value(preds, weights, prior)`: the weighted sum over the weighted tasks. If a task's prediction is
# missing or `NaN`, use `prior[task]`. A predicted `"report"` probability above 0.5 makes the value
# `-inf` regardless.
# %% [starter]
def value(preds, weights, prior):
    return sum(weights[t] * preds.get(t, 0) for t in weights)
# %% [solution]
import math

def value(preds, weights, prior):
    def get(task):
        p = preds.get(task)
        return prior[task] if p is None or math.isnan(p) else p
    if "report" in weights and get("report") > 0.5:
        return float("-inf")
    return sum(w * get(t) for t, w in weights.items())
# %% [check]
W = {"click": 1, "like": 2, "report": -10}
P = {"click": 0.2, "like": 0.1, "report": 0.01}
assert abs(value({"click": 0.5, "like": 0.25, "report": 0.0}, W, P) - 1.0) < 1e-9
assert abs(value({"click": float("nan")}, W, P) - 0.3) < 1e-9
assert value({"click": 1, "like": 1, "report": 0.9}, W, P) == float("-inf")
