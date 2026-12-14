# %% [task] Harder: a long request must not starve the rest
# Write `schedule(prompts, chunk)`: `prompts` are token counts. Process them in rounds, giving each
# unfinished prompt at most `chunk` tokens per round, in order. Return the round in which each finishes
# (starting at 1). Raise `ValueError` if `chunk < 1`.
# %% [starter]
def schedule(prompts, chunk):
    return list(range(1, len(prompts) + 1))
# %% [solution]
def schedule(prompts, chunk):
    if chunk < 1:
        raise ValueError("chunk")
    return [max(1, -(-n // chunk)) for n in prompts]
# %% [check]
assert schedule([10000, 100, 512, 513], 512) == [20, 1, 1, 2]
assert schedule([], 8) == []
try:
    schedule([1], 0)
    raise AssertionError("chunk 0 never finishes")
except ValueError:
    pass
