# %% [task] Harder: score the unanswerable
# Write `evaluate(cases)`: each is `{"expected": set of doc ids, "retrieved": list, "refused": bool}`; an
# empty `expected` means unanswerable. Return `(recall, refusal_accuracy)`: mean recall over answerable
# cases and share of unanswerable ones refused; `None` when there are none.
# %% [starter]
def evaluate(cases):
    r = [len(c["expected"] & set(c["retrieved"])) / max(len(c["expected"]), 1) for c in cases]
    return sum(r) / len(r), None
# %% [solution]
def evaluate(cases):
    recalls = [len(c["expected"] & set(c["retrieved"])) / len(c["expected"]) for c in cases if c["expected"]]
    refusals = [c["refused"] for c in cases if not c["expected"]]
    mean = lambda v: sum(v) / len(v) if v else None
    return mean(recalls), mean(refusals)
# %% [check]
cases = [{"expected": {1, 2}, "retrieved": [1, 9], "refused": False}, {"expected": {3}, "retrieved": [3], "refused": False},
         {"expected": set(), "retrieved": [5], "refused": True}, {"expected": set(), "retrieved": [], "refused": False}]
assert evaluate(cases) == (0.75, 0.5)
assert evaluate(cases[:2]) == (0.75, None) and evaluate([]) == (None, None)
