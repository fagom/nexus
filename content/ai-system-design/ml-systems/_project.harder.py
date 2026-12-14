# %% [task] Harder: the model service fails
# Write `score(user, model, defaults, log)`: return the model's probability. If it raises or returns
# something outside 0 to 1 (including `NaN`), return `defaults[user["segment"]]`, or
# `defaults["other"]`, and append the reason `"error"` or `"invalid"` to `log`.
# %% [starter]
def score(user, model, defaults, log):
    return model(user)
# %% [solution]
def score(user, model, defaults, log):
    try:
        p = model(user)
    except Exception:
        log.append("error")
    else:
        if 0 <= p <= 1:
            return p
        log.append("invalid")
    return defaults.get(user.get("segment"), defaults["other"])
# %% [check]
d = {"pro": 0.1, "other": 0.3}
log = []
def boom(u):
    raise TimeoutError
assert score({"segment": "pro"}, lambda u: 0.8, d, log) == 0.8 and log == []
assert score({"segment": "pro"}, boom, d, log) == 0.1
assert score({"segment": "new"}, lambda u: float("nan"), d, log) == 0.3
assert score({}, lambda u: 1.5, d, log) == 0.3
assert log == ["error", "invalid", "invalid"]
