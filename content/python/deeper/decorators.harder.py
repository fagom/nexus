# %% [task] Harder: a circuit breaker decorator
# Write `breaker(limit)`: after `limit` consecutive failures the wrapped function raises
# `RuntimeError("open")` without being called. A success resets the count. Each decorated function has
# its own count.
# %% [starter]
def breaker(limit):
    def decorate(fn):
        return fn
    return decorate
# %% [solution]
import functools

def breaker(limit):
    def decorate(fn):
        failures = 0

        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            nonlocal failures
            if failures >= limit:
                raise RuntimeError("open")
            try:
                result = fn(*args, **kwargs)
            except Exception:
                failures += 1
                raise
            failures = 0
            return result
        return wrapper
    return decorate
# %% [check]
calls = []
@breaker(2)
def call(ok):
    calls.append(ok)
    if not ok:
        raise ValueError
    return "ok"
@breaker(2)
def other():
    return 1
def go(ok):
    try:
        return call(ok)
    except ValueError:
        return "failed"
    except RuntimeError as e:
        return str(e)
assert [go(False), go(True), go(False), go(False), go(True)] == ["failed", "ok", "failed", "failed", "open"]
assert len(calls) == 4 and other() == 1
