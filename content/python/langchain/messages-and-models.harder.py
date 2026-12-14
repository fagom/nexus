# %% [task] Harder: trim history without breaking it
# Write `trim(history, keep)`: `history` is a list of `(role, text)`. Keep every `"system"` message and the
# last `keep` others. A `"tool"` message must not survive without the `"ai"` message just before its group.
# %% [starter]
def trim(history, keep):
    return history[-keep:]
# %% [solution]
def trim(history, keep):
    system = [m for m in history if m[0] == "system"]
    rest = [m for m in history if m[0] != "system"]
    recent = rest[-keep:] if keep > 0 else []
    while recent and recent[0][0] == "tool":
        recent = recent[1:]
    return system + recent
# %% [check]
h = [("system", "s"), ("human", "a"), ("ai", "call"), ("tool", "r1"), ("tool", "r2"), ("ai", "done"), ("human", "b")]
assert trim(h, 3) == [("system", "s"), ("ai", "done"), ("human", "b")]
assert trim(h, 5)[1:3] == [("ai", "call"), ("tool", "r1")]
assert trim(h, 4) == [("system", "s"), ("ai", "done"), ("human", "b")], "no orphan tool results"
assert trim(h, 0) == [("system", "s")]
