# %% [lab] 45 | Compare two runs
# %%
base = [{"id": "a", "passed": True, "tag": "orders", "cost": 0.10}, {"id": "b", "passed": True, "tag": "orders", "cost": 0.10},
        {"id": "c", "passed": False, "tag": "refunds", "cost": 0.20}, {"id": "d", "passed": True, "tag": "safety", "cost": 0.10}]
new = [{"id": "a", "passed": True, "tag": "orders", "cost": 0.10}, {"id": "b", "passed": False, "tag": "orders", "cost": 0.12},
       {"id": "c", "passed": True, "tag": "refunds", "cost": 0.20}, {"id": "d", "passed": True, "tag": "safety", "cost": 0.10}]
print(len(base))
# %% [task] Score a run
# Write `score(results)` returning a dict with `pass_rate` (passed cases over all cases, rounded to 3 decimals, 0.0 for no results), `by_tag` (the same rate per `tag`, rounded to 3) and `cost`
# (the sum of `cost`, rounded to 4).
# %% [starter]
def score(results):
    return {"pass_rate": 0.0, "by_tag": {}, "cost": 0.0}
# %% [hint]
# Group the results by tag in a dict of lists.
# %% [solution]
def score(results):
    by = {}
    for r in results:
        by.setdefault(r["tag"], []).append(r["passed"])
    rate = lambda xs: round(sum(xs) / len(xs), 3) if xs else 0.0
    return {"pass_rate": rate([r["passed"] for r in results]),
            "by_tag": {t: rate(v) for t, v in by.items()},
            "cost": round(sum(r["cost"] for r in results), 4)}
# %% [check]
assert score(base) == {"pass_rate": 0.75, "by_tag": {"orders": 1.0, "refunds": 0.0, "safety": 1.0}, "cost": 0.5}, score(base)
assert score(new)["pass_rate"] == 0.75 and score(new)["cost"] == 0.52
assert score([]) == {"pass_rate": 0.0, "by_tag": {}, "cost": 0.0}
# %% [task] Decide pass or fail
# Write `compare(base, new, tolerance=0.02, max_cost_increase=0.2, must_pass=())` returning `{"verdict", "reasons", "regressions", "fixes"}`. Match the results by `id` and use only ids present in both.
# `regressions` are the ids that passed in the baseline and fail in the new run, `fixes` the opposite, both sorted. Reasons, in this order: `"pass rate down X"` (X is the drop formatted with 3 decimals) when the new pass rate is lower than the
# baseline's by MORE than `tolerance`; one `"must-pass failed: <id>"` for each id in `must_pass` (sorted) that fails in the new run; `"cost up N%"` (N rounded to a whole percent) when the total cost grew by more than `max_cost_increase`
# of the baseline cost. The verdict is `"fail"` when there are any reasons, otherwise `"pass"`.
# %% [starter]
def compare(base, new, tolerance=0.02, max_cost_increase=0.2, must_pass=()):
    return {"verdict": "pass", "reasons": [], "regressions": [], "fixes": []}
# %% [hint]
# Build dicts by id, take the shared ids, then compute rates and costs over just those.
# %% [solution]
def compare(base, new, tolerance=0.02, max_cost_increase=0.2, must_pass=()):
    b = {r["id"]: r for r in base}
    n = {r["id"]: r for r in new}
    ids = sorted(set(b) & set(n))
    reg = [i for i in ids if b[i]["passed"] and not n[i]["passed"]]
    fix = [i for i in ids if not b[i]["passed"] and n[i]["passed"]]
    reasons = []
    if ids:
        rb = sum(b[i]["passed"] for i in ids) / len(ids)
        rn = sum(n[i]["passed"] for i in ids) / len(ids)
        if rb - rn > tolerance:
            reasons.append(f"pass rate down {rb - rn:.3f}")
    for i in sorted(must_pass):
        if i in n and not n[i]["passed"]:
            reasons.append(f"must-pass failed: {i}")
    cb, cn = sum(b[i]["cost"] for i in ids), sum(n[i]["cost"] for i in ids)
    if cb > 0 and cn > cb * (1 + max_cost_increase):
        reasons.append(f"cost up {round((cn / cb - 1) * 100)}%")
    return {"verdict": "fail" if reasons else "pass", "reasons": reasons, "regressions": reg, "fixes": fix}
# %% [check]
r = compare(base, new)
assert r == {"verdict": "pass", "reasons": [], "regressions": ["b"], "fixes": ["c"]}, r
r = compare(base, new, must_pass=["b", "d"])
assert r["verdict"] == "fail" and r["reasons"] == ["must-pass failed: b"], r
worse = [{**x, "passed": False} if x["id"] in ("a", "b") else x for x in new]
r = compare(base, worse)
assert r["reasons"] == ["pass rate down 0.250"] and r["regressions"] == ["a", "b"], r
pricey = [{**x, "cost": x["cost"] * 2} for x in new]
r = compare(base, pricey)
assert r["reasons"] == ["cost up 108%"], r
r = compare(base, new, tolerance=0.0)
assert r["verdict"] == "pass", "equal pass rates are not a drop"
assert compare(base, [{"id": "zzz", "passed": False, "tag": "x", "cost": 1}])["verdict"] == "pass", "no shared ids, nothing to compare"
assert compare(base, base)["verdict"] == "pass"
