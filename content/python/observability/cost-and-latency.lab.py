# %% [lab] 25 | What did that cost?
# %%
import numpy as np
import nexus_lab

model = nexus_lab.model(lambda m: "a short answer")
history, used = [], []
for i in range(5):
    history.append(("user", f"question number {i} with a few more words"))
    reply = model.invoke(history)
    history.append(reply)
    used.append(reply.usage_metadata["input_tokens"])
used
# %% [task] Cost and percentiles
# `calls` is a list of dicts with `model`, `input`, `output` and `ms`. `prices[model]` is
# `(input, output)` per million tokens. Write `report(calls, prices)` returning
# `{"cost": total, "p50": ..., "p95": ..., "top": model with the highest cost}`.
# %% [starter]
def report(calls, prices):
    return {}
# %% [solution]
def report(calls, prices):
    by_model = {}
    for c in calls:
        i, o = prices[c["model"]]
        by_model[c["model"]] = by_model.get(c["model"], 0) + (c["input"] * i + c["output"] * o) / 1e6
    ms = [c["ms"] for c in calls]
    return {"cost": sum(by_model.values()), "p50": float(np.percentile(ms, 50)),
            "p95": float(np.percentile(ms, 95)), "top": max(by_model, key=by_model.get)}
# %% [check]
calls = [{"model": "small", "input": 1_000_000, "output": 0, "ms": 100},
         {"model": "big", "input": 100_000, "output": 100_000, "ms": 300},
         {"model": "small", "input": 0, "output": 1_000_000, "ms": 200}]
r = report(calls, {"small": (1, 2), "big": (10, 30)})
assert abs(r["cost"] - 7.0) < 1e-9, r
assert r["p50"] == 200 and abs(r["p95"] - 290) < 1e-9 and r["top"] == "big", r
