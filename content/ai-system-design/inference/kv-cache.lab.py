# %% [lab] 35 | Why the KV cache matters
# %%
def work_without_cache(prompt, new):
    return sum(prompt + i for i in range(new))      # every step reprocesses everything

def work_with_cache(prompt, new):
    return prompt + (new - 1)                       # prefill once, then one token per step

work_without_cache(1000, 200), work_with_cache(1000, 200)
# %% [task] Size the cache
# Write `kv_bytes(tokens, layers, kv_heads, head_dim, batch=1, bytes_per=2)`: keys **and** values, for every
# layer. Then `max_batch(gpu_gb, weights_gb, tokens, layers, kv_heads, head_dim)`: how many sequences fit
# (GB = 1e9 bytes).
# %% [starter]
def kv_bytes(tokens, layers, kv_heads, head_dim, batch=1, bytes_per=2):
    return 0

def max_batch(gpu_gb, weights_gb, tokens, layers, kv_heads, head_dim):
    return 1
# %% [solution]
def kv_bytes(tokens, layers, kv_heads, head_dim, batch=1, bytes_per=2):
    return 2 * tokens * layers * kv_heads * head_dim * batch * bytes_per

def max_batch(gpu_gb, weights_gb, tokens, layers, kv_heads, head_dim):
    return int((gpu_gb - weights_gb) * 1e9 // kv_bytes(tokens, layers, kv_heads, head_dim))
# %% [check]
assert kv_bytes(1, 1, 1, 1) == 4
assert kv_bytes(8192, 32, 8, 128) == 2 * 8192 * 32 * 8 * 128 * 2
assert max_batch(80, 16, 8192, 32, 8, 128) == 64e9 // kv_bytes(8192, 32, 8, 128)
assert max_batch(80, 16, 8192, 32, 32, 128) < max_batch(80, 16, 8192, 32, 8, 128), "Fewer KV heads fit more users"
