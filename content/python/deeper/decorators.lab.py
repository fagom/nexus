# %% [lab] 30 | Retry and measure
# %%
import functools, time

def logged(fn):
    @functools.wraps(fn)
    def inner(*args, **kwargs):
        print(f"{fn.__name__}{args}")
        return fn(*args, **kwargs)
    return inner

@logged
def add(a, b):
    return a + b

add(2, 3), add.__name__
# %%
from contextlib import contextmanager

@contextmanager
def timed(label):
    start = time.perf_counter()
    try:
        yield
    finally:
        print(label, f"{(time.perf_counter() - start) * 1000:.1f} ms")

with timed("sleep"):
    time.sleep(0.02)
# %% [task] Write retry
# Write `retry(times)` so a function is called up to `times` times until it does not raise. If every
# attempt fails, raise the last error. Keep the function's name.
# %% [starter]
def retry(times):
    def decorate(fn):
        return fn
    return decorate
# %% [solution]
def retry(times):
    def decorate(fn):
        @functools.wraps(fn)
        def inner(*args, **kwargs):
            for attempt in range(times):
                try:
                    return fn(*args, **kwargs)
                except Exception:
                    if attempt == times - 1:
                        raise
        return inner
    return decorate
# %% [check]
calls = []
@retry(3)
def flaky():
    calls.append(1)
    if len(calls) < 3:
        raise ValueError("not yet")
    return "ok"
assert flaky() == "ok" and len(calls) == 3, "Retry until it succeeds"
assert flaky.__name__ == "flaky", "Use functools.wraps"
@retry(2)
def broken():
    raise KeyError("always")
try:
    broken()
except KeyError:
    pass
else:
    raise AssertionError("After the last attempt the error should be raised")
