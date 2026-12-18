# %% [task] Harder: Fail on regression
# Write `compare_runs(base, new, tolerance=0.05, max_cost_increase=0.25, must_pass=())` returning `{"verdict": "pass" or "fail", "reasons": [...], "regressions": [...], "fixes": [...]}`. Match cases by name and only look at names in both. A regression is a case whose score dropped by more than `tolerance`; a fix is one that rose by more than `tolerance`. Reasons, in order: `"regression: <name>"` for each regression
# (in case order), `"must-pass below base: <name>"` for each name in `must_pass` whose new score is lower than its base score (and was not already listed as a regression), and `"cost up <N>%"` (percentage rounded to a whole number) when `costUsd` rose by more than `max_cost_increase` as a fraction of the base cost (skip when the base cost is 0). The verdict is `fail` when there are any reasons.
# %% [starter]
def compare_runs(base, new, tolerance=0.05, max_cost_increase=0.25, must_pass=()):
    return {"verdict": "pass", "reasons": [], "regressions": [], "fixes": []}
# %% [hint]
# Build `{name: score}` for each run first.
# %% [solution]
def compare_runs(base, new, tolerance=0.05, max_cost_increase=0.25, must_pass=()):
    b = {c["name"]: c["aggregates"]["score"] for c in base["cases"]}
    n = {c["name"]: c["aggregates"]["score"] for c in new["cases"]}
    shared = [c["name"] for c in new["cases"] if c["name"] in b]
    regressions = [k for k in shared if b[k] - n[k] > tolerance]
    fixes = [k for k in shared if n[k] - b[k] > tolerance]
    reasons = [f"regression: {k}" for k in regressions]
    reasons += [f"must-pass below base: {k}" for k in must_pass if k in b and k in n and n[k] < b[k] and k not in regressions]
    bc, nc = base.get("costUsd", 0), new.get("costUsd", 0)
    if bc and (nc - bc) / bc > max_cost_increase + 1e-9:
        reasons.append(f"cost up {round((nc - bc) / bc * 100)}%")
    return {"verdict": "fail" if reasons else "pass", "reasons": reasons, "regressions": regressions, "fixes": fixes}
# %% [check]
r = compare_runs(base, new)
assert r == {"verdict": "fail", "reasons": ["regression: b"], "regressions": ["b"], "fixes": ["c"]}, r
r = compare_runs(base, new, tolerance=0.5)
assert r["verdict"] == "pass" and r["regressions"] == [] and r["fixes"] == []
r = compare_runs(base, dict(new, costUsd=2.4), tolerance=0.5)
assert r["reasons"] == ["cost up 100%"], r
slight = {"cases": [{"name": "a", "aggregates": {"score": 0.97}}], "costUsd": 1.0}
r = compare_runs({"cases": [{"name": "a", "aggregates": {"score": 1.0}}], "costUsd": 1.0}, slight, must_pass=["a"])
assert r["reasons"] == ["must-pass below base: a"] and r["regressions"] == [], r
assert compare_runs(base, base)["verdict"] == "pass"
