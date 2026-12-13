# %% [lab] 45 | Replayable runs and idempotent tools
# %%
effects = []

def charge(amount):
    effects.append(amount)
    return f"charged {amount}"

"a worker may crash after any step"
# %% [task] Resume from the event log
# Write `run(steps, log, crash_after=None)`: `steps` is a list of `(key, function, argument)`. For each step,
# reuse the result in `log[key]` if present; otherwise call the function and record it. After executing
# `crash_after` new steps, raise `RuntimeError`. Return the results in order.
# %% [starter]
def run(steps, log, crash_after=None):
    return [fn(arg) for _, fn, arg in steps]
# %% [solution]
def run(steps, log, crash_after=None):
    done, out = 0, []
    for key, fn, arg in steps:
        if key not in log:
            if crash_after is not None and done >= crash_after:
                raise RuntimeError("worker crashed")
            log[key] = fn(arg)
            done += 1
        out.append(log[key])
    return out
# %% [check]
effects.clear()
steps, log = [("s1", charge, 10), ("s2", charge, 20), ("s3", charge, 30)], {}
try:
    run(steps, log, crash_after=2)
except RuntimeError:
    pass
else:
    raise AssertionError("It should have crashed after two steps")
assert run(steps, log) == ["charged 10", "charged 20", "charged 30"]
assert effects == [10, 20, 30], f"Nothing may be charged twice: {effects}"
