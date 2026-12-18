# %% [lab] 45 | The gate
# %%
base = {"partial": False, "aggregates": {"overallScore": 0.9, "casesPassed": 3, "casesTotal": 4, "meanDelta": 0.4}, "costUsd": 1.2,
        "cases": [{"name": "a", "aggregates": {"score": 1.0, "delta": 0.5}}, {"name": "b", "aggregates": {"score": 1.0, "delta": 0.4}},
                  {"name": "c", "aggregates": {"score": 0.6, "delta": 0.3}}, {"name": "d", "aggregates": {"score": 1.0, "delta": 0.4}}]}
new = {"partial": False, "aggregates": {"overallScore": 0.9, "casesPassed": 3, "casesTotal": 4, "meanDelta": 0.38}, "costUsd": 1.5,
       "cases": [{"name": "a", "aggregates": {"score": 1.0, "delta": 0.5}}, {"name": "b", "aggregates": {"score": 0.6, "delta": 0.1}},
                 {"name": "c", "aggregates": {"score": 1.0, "delta": 0.7}}, {"name": "d", "aggregates": {"score": 1.0, "delta": 0.4}}]}
print(base["aggregates"]["overallScore"])
# %% [task] Predict the exit code
# Write `exit_code(result, threshold=1.0, load_errors=0, interrupted=None)`. `interrupted` is `None`, `"sigint"` (130) or `"sigterm"` (143), and takes priority. Next, a `partial` result returns 2. Then return 1 when `load_errors` is above 0, when there are no cases, or when any case's score is below `threshold` (with a tolerance of 1e-9). Otherwise 0.
# %% [starter]
def exit_code(result, threshold=1.0, load_errors=0, interrupted=None):
    return 0
# %% [hint]
# Check the conditions in the order given.
# %% [solution]
def exit_code(result, threshold=1.0, load_errors=0, interrupted=None):
    if interrupted == "sigint":
        return 130
    if interrupted == "sigterm":
        return 143
    if result.get("partial"):
        return 2
    cases = result.get("cases", [])
    if load_errors > 0 or not cases:
        return 1
    if any(c["aggregates"]["score"] < threshold - 1e-9 for c in cases):
        return 1
    return 0
# %% [check]
assert exit_code(base, 0.6) == 0 and exit_code(base, 1.0) == 1 and exit_code(base) == 1
assert exit_code(base, 0.5, load_errors=1) == 1
assert exit_code({"cases": []}) == 1
assert exit_code(dict(base, partial=True), 0.0) == 2
assert exit_code(dict(base, partial=True), 0.0, interrupted="sigint") == 130 and exit_code(base, 0.0, interrupted="sigterm") == 143
assert exit_code({"cases": [{"name": "x", "aggregates": {"score": 0.8}}]}, 0.8) == 0
# %% [task] Read the results
# Write `summarize(result, threshold=1.0)` returning a list of lines: first `"overall <overallScore> (<casesPassed>/<casesTotal> cases) cost $<costUsd with 2 decimals>"`, then, when `meanDelta` is present, `"plugin adds <meanDelta>"`, then one line per case below the threshold, in order: `"FAIL <name> <score>"` (with `+<delta>` appended when a delta exists, formatted with a sign and 2 decimals, for example `FAIL c 0.6 (+0.30)`). A partial result adds the line `"PARTIAL: results are incomplete"` at the end.
# %% [starter]
def summarize(result, threshold=1.0):
    return []
# %% [hint]
# `f"{delta:+.2f}"` gives a signed two-decimal number.
# %% [solution]
def summarize(result, threshold=1.0):
    a = result["aggregates"]
    lines = [f"overall {a['overallScore']} ({a['casesPassed']}/{a['casesTotal']} cases) cost ${result.get('costUsd', 0):.2f}"]
    if a.get("meanDelta") is not None:
        lines.append(f"plugin adds {a['meanDelta']}")
    for c in result["cases"]:
        s = c["aggregates"]["score"]
        if s < threshold - 1e-9:
            d = c["aggregates"].get("delta")
            lines.append(f"FAIL {c['name']} {s}" + (f" ({d:+.2f})" if d is not None else ""))
    if result.get("partial"):
        lines.append("PARTIAL: results are incomplete")
    return lines
# %% [check]
assert summarize(base) == ["overall 0.9 (3/4 cases) cost $1.20", "plugin adds 0.4", "FAIL c 0.6 (+0.30)"], summarize(base)
assert summarize(base, 0.5) == ["overall 0.9 (3/4 cases) cost $1.20", "plugin adds 0.4"]
p = {"partial": True, "aggregates": {"overallScore": 0.5, "casesPassed": 0, "casesTotal": 1}, "costUsd": 0.0, "cases": [{"name": "z", "aggregates": {"score": 0.5}}]}
assert summarize(p) == ["overall 0.5 (0/1 cases) cost $0.00", "FAIL z 0.5", "PARTIAL: results are incomplete"], summarize(p)
