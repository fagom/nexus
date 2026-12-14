# %% [task] Harder: the tool times out
# Write `call_tool(fn, args, attempts=3, idempotent=True)`: retry `TimeoutError` only when the tool is
# idempotent. Return `{"ok": True, "value": v}` or `{"ok": False, "error": "timeout"|"invalid"}` where
# `"invalid"` is for `ValueError` or `TypeError` (never retried).
# %% [starter]
def call_tool(fn, args, attempts=3, idempotent=True):
    return {"ok": True, "value": fn(**args)}
# %% [solution]
def call_tool(fn, args, attempts=3, idempotent=True):
    for _ in range(attempts if idempotent else 1):
        try:
            return {"ok": True, "value": fn(**args)}
        except TimeoutError:
            continue
        except (ValueError, TypeError):
            return {"ok": False, "error": "invalid"}
    return {"ok": False, "error": "timeout"}
# %% [check]
def counting(error, succeed_at=99):
    n = []
    def fn(x):
        n.append(1)
        if len(n) < succeed_at:
            raise error
        return x
    return fn, n
f, n = counting(TimeoutError(), 3)
assert call_tool(f, {"x": 5}) == {"ok": True, "value": 5} and len(n) == 3
f, n = counting(TimeoutError())
assert call_tool(f, {"x": 1}, idempotent=False) == {"ok": False, "error": "timeout"} and len(n) == 1, "a payment must not repeat"
f, n = counting(ValueError())
assert call_tool(f, {"x": 1}) == {"ok": False, "error": "invalid"} and len(n) == 1
assert call_tool(lambda x: x, {"y": 1}) == {"ok": False, "error": "invalid"}
