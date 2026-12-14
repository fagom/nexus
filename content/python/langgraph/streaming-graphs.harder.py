# %% [task] Harder: relay safely
# Write `relay(events, send, cancelled)`: `events` yields `(kind, data)`. Forward only `"progress"` and
# `"token"` events, stop as soon as `cancelled()` is true without reading further, and always finish with
# exactly one `("end", status)` where status is `"ok"`, `"cancelled"` or `"error"`.
# %% [starter]
def relay(events, send, cancelled):
    for event in events:
        send(event)
    send(("end", "ok"))
# %% [solution]
def relay(events, send, cancelled):
    status = "ok"
    try:
        it = iter(events)
        while True:
            if cancelled():
                status = "cancelled"
                break
            try:
                kind, data = next(it)
            except StopIteration:
                break
            if kind in ("progress", "token"):
                send((kind, data))
    except Exception:
        status = "error"
    send(("end", status))
# %% [check]
def run(events, stop_after=99):
    out = []
    relay(events, out.append, lambda: len(out) >= stop_after)
    return out
assert run([("token", "a"), ("state", {"secret": 1}), ("progress", 2)]) == [("token", "a"), ("progress", 2), ("end", "ok")]
def broken():
    yield ("token", "a")
    raise RuntimeError
assert run(broken()) == [("token", "a"), ("end", "error")]
read = []
def many():
    for i in range(10):
        read.append(i)
        yield ("token", i)
assert run(many(), 2)[-1] == ("end", "cancelled") and len(read) == 2
