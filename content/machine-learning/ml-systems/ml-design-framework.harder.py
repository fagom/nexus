# %% [task] Harder: can it be served at all?
# Write `check(design)`: keys `qps`, `latency_ms`, `budget_ms`, `per_server_qps`, `servers`, `labels`,
# `fallback`. Return sorted problems: `"latency"`, `"capacity"` (need 30% spare and survive losing one
# server), `"no labels"`, `"no fallback"`.
# %% [starter]
def check(design):
    return ["latency"] if design["latency_ms"] > design["budget_ms"] else []
# %% [solution]
def check(design):
    d, out = design, []
    if d["latency_ms"] > d["budget_ms"]:
        out.append("latency")
    if (d["servers"] - 1) * d["per_server_qps"] < d["qps"] * 1.3:
        out.append("capacity")
    if not d["labels"]:
        out.append("no labels")
    if not d["fallback"]:
        out.append("no fallback")
    return sorted(out)
# %% [check]
ok = dict(qps=100, latency_ms=40, budget_ms=50, per_server_qps=50, servers=4, labels="chargebacks", fallback="rules")
assert check(ok) == []
assert check({**ok, "servers": 3}) == ["capacity"]
assert check({**ok, "latency_ms": 60, "labels": None, "fallback": ""}) == ["latency", "no fallback", "no labels"]
