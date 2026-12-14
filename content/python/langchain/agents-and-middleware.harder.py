# %% [task] Harder: an agent loop with a budget
# Write `run(model, tools, max_steps)`: `model(history)` returns `("tool", name, arg)` or `("final",
# text)`. Append `(name, result)` to history. An unknown tool or a raising tool adds `(name, "error")`.
# Stop with `"gave up"` after `max_steps` model calls, or when the same call is requested a third time.
# %% [starter]
def run(model, tools, max_steps):
    history = []
    while True:
        step = model(history)
        if step[0] == "final":
            return step[1]
        history.append((step[1], tools[step[1]](step[2])))
# %% [solution]
def run(model, tools, max_steps):
    history, seen = [], {}
    for _ in range(max_steps):
        step = model(history)
        if step[0] == "final":
            return step[1]
        _, name, arg = step
        seen[(name, arg)] = seen.get((name, arg), 0) + 1
        if seen[(name, arg)] >= 3:
            break
        try:
            history.append((name, tools[name](arg)))
        except Exception:
            history.append((name, "error"))
    return "gave up"
# %% [check]
def script(*steps):
    it = iter(steps)
    calls = []
    def model(history):
        calls.append(list(history))
        if len(calls) > 50:
            raise AssertionError("the loop never stops")
        return next(it)
    return model, calls
tools = {"double": lambda x: x * 2, "boom": lambda x: 1 / 0}
model, calls = script(("tool", "boom", 1), ("tool", "nope", 1), ("final", "ok"))
assert run(model, tools, 5) == "ok" and calls[-1] == [("boom", "error"), ("nope", "error")]
model, calls = script(*[("tool", "double", 1)] * 10)
assert run(model, tools, 9) == "gave up" and len(calls) == 3
model, calls = script(*[("tool", "double", i) for i in range(10)])
assert run(model, tools, 4) == "gave up" and len(calls) == 4
