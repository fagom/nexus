# %% [lab] 40 | Chunked prefill
# Simulation: one iteration handles at most `budget` tokens; each decoding request costs 1 token.
# %%
decoders, prompt = 8, 10_000
"one long prompt arrives while 8 users are streaming"
# %% [task] Schedule the iterations
# Write `schedule(decoders, prompt, budget, chunk)` returning the list of iteration costs until the prompt is
# read. With `chunk=False` the whole prompt goes in one iteration with the decoders. With `chunk=True` each
# iteration is the decoders plus as much prompt as fits in `budget`.
# %% [starter]
def schedule(decoders, prompt, budget, chunk):
    return [decoders]
# %% [solution]
def schedule(decoders, prompt, budget, chunk):
    if not chunk:
        return [decoders + prompt]
    out, left = [], prompt
    while left:
        take = min(left, budget - decoders)
        out.append(decoders + take)
        left -= take
    return out
# %% [check]
assert schedule(8, 10_000, 512, False) == [10_008]
c = schedule(8, 10_000, 512, True)
assert max(c) <= 512 and sum(c) - 8 * len(c) == 10_000 and len(c) == 20, (len(c), max(c))
assert max(c) < schedule(8, 10_000, 512, False)[0] / 15, "Streaming users no longer stall"
