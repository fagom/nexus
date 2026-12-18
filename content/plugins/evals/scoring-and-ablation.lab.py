# %% [lab] 45 | Scoring
# %%
graders = [{"name": "fired", "type": "tool_used", "weight": 1, "arm": "with-only"},
           {"name": "tests", "type": "regex", "weight": 2},
           {"name": "quality", "type": "llm", "weight": 1}]
print([g["name"] for g in graders])
# %% [task] A run score
# Write `run_score(passed, graders)` where `passed` maps a grader name to a boolean. The score is the sum of the weights of passed graders divided by the sum of all weights (weights default to 1), rounded to 3 decimals. A grader missing from `passed` counts as failed. No graders gives `0.0`.
# %% [starter]
def run_score(passed, graders):
    return 0.0
# %% [hint]
# `g.get("weight", 1)`.
# %% [solution]
def run_score(passed, graders):
    total = sum(g.get("weight", 1) for g in graders)
    if not total:
        return 0.0
    got = sum(g.get("weight", 1) for g in graders if passed.get(g["name"]))
    return round(got / total, 3)
# %% [check]
assert run_score({"fired": True, "tests": True, "quality": True}, graders) == 1.0
assert run_score({"fired": True, "tests": False, "quality": True}, graders) == 0.5
assert run_score({"tests": True}, graders) == 0.5
assert run_score({}, graders) == 0.0 and run_score({"a": True}, []) == 0.0
assert run_score({"x": True}, [{"name": "x"}, {"name": "y"}]) == 0.5
# %% [task] A case score
# Write `case_score(runs, graders)` where `runs` is a list of `passed` dicts, one per run. Return the mean of `run_score` over the runs, rounded to 3 decimals (0.0 for no runs). Write `case_passes(runs, graders, threshold=1.0)` returning true when `case_score` is at least `threshold` (compare the unrounded mean, with a tiny tolerance of 1e-9 below the threshold).
# %% [starter]
def case_score(runs, graders):
    return 0.0

def case_passes(runs, graders, threshold=1.0):
    return False
# %% [hint]
# Keep the unrounded mean for the comparison.
# %% [solution]
def _mean(runs, graders):
    return sum(run_score(r, graders) for r in runs) / len(runs) if runs else 0.0

def case_score(runs, graders):
    return round(_mean(runs, graders), 3)

def case_passes(runs, graders, threshold=1.0):
    return bool(runs) and _mean(runs, graders) >= threshold - 1e-9
# %% [check]
good = {"fired": True, "tests": True, "quality": True}
bad = {"fired": True, "tests": False, "quality": True}
assert case_score([good, good, bad], graders) == 0.833
assert case_passes([good, good, good], graders) and not case_passes([good, good, bad], graders)
assert case_passes([good, good, bad], graders, 0.8) and not case_passes([good, good, bad], graders, 0.9)
assert case_score([], graders) == 0.0 and not case_passes([], graders, 0.0)
third = {"fired": True, "tests": True, "quality": False}
assert case_passes([good, third, good], graders, 0.833) , "unrounded mean 0.8888 clears 0.833"
