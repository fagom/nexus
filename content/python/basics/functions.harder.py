# %% [task] Harder: a retry decorator
# Write `retry(attempts, on)` — a decorator that retries only the exception types in `on`, re-raises the
# last one after `attempts` tries and keeps the function's name.
# %% [starter]
def retry(attempts, on):
    def decorate(fn):
        def wrapper(*args, **kwargs):
            for _ in range(attempts):
                try:
                    return fn(*args, **kwargs)
                except Exception:
                    pass
        return wrapper
    return decorate
# %% [solution]
import functools

def retry(attempts, on):
    def decorate(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for attempt in range(1, attempts + 1):
                try:
                    return fn(*args, **kwargs)
                except on:
                    if attempt == attempts:
                        raise
        return wrapper
    return decorate
# %% [check]
def runs(error, attempts=3):
    n = []
    @retry(attempts, (ConnectionError,))
    def fetch():
        n.append(1)
        raise error
    assert fetch.__name__ == "fetch", "keep the name"
    try:
        fetch()
    except type(error):
        return len(n)
    raise AssertionError("the failure must reach the caller")
assert runs(ConnectionError()) == 3
assert runs(ValueError()) == 1, "do not retry other errors"
