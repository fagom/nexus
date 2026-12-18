# %% [task] Harder: Choose an effort level
# Write `choose_effort(results, bar)`. `results` maps an effort level to `{"accuracy": a, "cost": c}` measured on the same eval set. Return the level with the lowest cost among those with
# `accuracy >= bar`. If costs tie, prefer the lower effort (order `low`, `medium`, `high`, `xhigh`, `max`). Return `None` when no level meets the bar.
# %% [starter]
def choose_effort(results, bar):
    return None
# %% [hint]
# Filter, then take the minimum by the pair (cost, position in the order).
# %% [solution]
def choose_effort(results, bar):
    order = ("low", "medium", "high", "xhigh", "max")
    ok = [lvl for lvl, r in results.items() if r["accuracy"] >= bar]
    if not ok:
        return None
    return min(ok, key=lambda lvl: (results[lvl]["cost"], order.index(lvl)))
# %% [check]
res = {"low": {"accuracy": 0.71, "cost": 0.4}, "medium": {"accuracy": 0.86, "cost": 0.9}, "high": {"accuracy": 0.9, "cost": 1.6},
       "xhigh": {"accuracy": 0.9, "cost": 3.1}, "max": {"accuracy": 0.91, "cost": 5.0}}
assert choose_effort(res, 0.85) == "medium"
assert choose_effort(res, 0.9) == "high"
assert choose_effort(res, 0.5) == "low"
assert choose_effort(res, 0.95) is None
tie = {"high": {"accuracy": 0.9, "cost": 1.0}, "medium": {"accuracy": 0.9, "cost": 1.0}}
assert choose_effort(tie, 0.9) == "medium"
