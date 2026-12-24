# %% [task] Harder: size the model before you run it
# Write `memory_gb(params, batch, seq, layers, heads, head_dim, bytes_per=2)`: weights plus a KV cache of
# keys **and** values for every layer, in GiB. Write `max_batch(budget_gb, ...)` with the same other
# arguments: the largest batch that fits, 0 if the weights alone do not.
# %% [starter]
def memory_gb(params, batch, seq, layers, heads, head_dim, bytes_per=2):
    return params * bytes_per / 2**30

def max_batch(budget_gb, params, seq, layers, heads, head_dim, bytes_per=2):
    return 1
# %% [solution]
def memory_gb(params, batch, seq, layers, heads, head_dim, bytes_per=2):
    cache = 2 * batch * seq * layers * heads * head_dim
    return (params + cache) * bytes_per / 2**30

def max_batch(budget_gb, params, seq, layers, heads, head_dim, bytes_per=2):
    weights = params * bytes_per
    each = 2 * seq * layers * heads * head_dim * bytes_per
    return max(0, int((budget_gb * 2**30 - weights) // each))
# %% [check]
cfg = dict(layers=32, heads=32, head_dim=128)
assert abs(memory_gb(2**30, 1, 4096, **cfg) - 4.0) < 1e-9
assert max_batch(24, 7 * 2**30, 4096, **cfg) == 5
assert max_batch(4, 7 * 2**30, 4096, **cfg) == 0
