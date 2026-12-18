# %% [task] Harder: With and without
# Write `ablation(with_runs, without_runs, graders)` returning `{"with": ..., "without": ..., "delta": ...}`. Both arms are scored with `case_score`, but graders whose `arm` is `"with-only"` are left out of the score in both arms (graders with `arm: "both"` or no arm count). `delta` is `with - without`, rounded to 3 decimals. When `without_runs` is empty, `without` and `delta` are `None`.
# %% [starter]
def ablation(with_runs, without_runs, graders):
    return {"with": 0.0, "without": None, "delta": None}
# %% [hint]
# Filter the graders once, then reuse `case_score`.
# %% [solution]
def ablation(with_runs, without_runs, graders):
    scored = [g for g in graders if g.get("arm") != "with-only"]
    w = case_score(with_runs, scored)
    if not without_runs:
        return {"with": w, "without": None, "delta": None}
    wo = case_score(without_runs, scored)
    return {"with": w, "without": wo, "delta": round(w - wo, 3)}
# %% [check]
with_runs = [{"fired": True, "tests": True, "quality": True}] * 3
without_runs = [{"tests": True, "quality": False}, {"tests": False, "quality": False}, {"tests": True, "quality": True}]
r = ablation(with_runs, without_runs, graders)
assert r == {"with": 1.0, "without": 0.556, "delta": 0.444}, r
assert ablation(with_runs, [], graders) == {"with": 1.0, "without": None, "delta": None}
forced = [dict(g, arm="both") if g["name"] == "fired" else g for g in graders]
assert ablation(with_runs, without_runs, forced)["without"] == 0.417, ablation(with_runs, without_runs, forced)
