# %% [task] Harder: Find what broke the cache
# Write `first_divergence(prev, new)`. `prev` and `new` are lists of prompt blocks (strings) in render order: tools, system, then messages. Return the index of the first block
# that differs, treating a missing block as different (so a longer or shorter list diverges at the shorter list's length), or `None` when the lists are identical.
# Everything from that index onward cannot be read from the cache.
# %% [starter]
def first_divergence(prev, new):
    return None
# %% [hint]
# Compare with `zip`, then check the lengths.
# %% [solution]
def first_divergence(prev, new):
    for i, (a, b) in enumerate(zip(prev, new)):
        if a != b:
            return i
    return None if len(prev) == len(new) else min(len(prev), len(new))
# %% [check]
tools = "tools: search,fetch"
before = [tools, "system: You are a support agent. Time: 10:01", "user: hi", "assistant: hello", "user: refund?"]
after = [tools, "system: You are a support agent. Time: 10:02", "user: hi", "assistant: hello", "user: refund?"]
assert first_divergence(before, after) == 1, "a timestamp in the system prompt breaks everything after it"
assert first_divergence(before, before) is None
assert first_divergence(before, before + ["assistant: sure", "user: thanks"]) == 5, "appending only extends the prefix"
assert first_divergence(before, ["tools: fetch,search"] + before[1:]) == 0, "a reordered tool list breaks the whole cache"
assert first_divergence(before, before[:3]) == 3
