# %% [task] Harder: retry with a deadline
# Write `poll(fetch, timeout, clock, sleep)`: call `fetch()` until it returns something other than
# `None`. Wait 1, 2, 4 ... seconds between calls, never more than 8, and never past the deadline.
# Raise `TimeoutError` when time is up.
# %% [starter]
def poll(fetch, timeout, clock, sleep):
    while True:
        result = fetch()
        if result is not None:
            return result
        sleep(1)
# %% [solution]
def poll(fetch, timeout, clock, sleep):
    deadline, delay = clock() + timeout, 1
    while True:
        result = fetch()
        if result is not None:
            return result
        remaining = deadline - clock()
        if remaining <= 0:
            raise TimeoutError("gave up")
        sleep(min(delay, remaining))
        delay = min(delay * 2, 8)
# %% [check]
now, waits, calls = [0], [], []
def sleep(s):
    waits.append(s)
    now[0] += s
    if len(waits) > 50:
        raise AssertionError("it never gave up")
try:
    poll(lambda: None, 20, lambda: now[0], sleep)
    raise AssertionError("expected TimeoutError")
except TimeoutError:
    pass
assert waits == [1, 2, 4, 8, 5], waits
assert poll(lambda: 0, 1, lambda: now[0], sleep) == 0, "0 is a real result"
