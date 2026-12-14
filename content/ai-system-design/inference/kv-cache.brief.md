### What this is about
To produce each new token a model looks back at all earlier ones. The **KV cache** saves that work instead of redoing it, and it is usually what limits how many users one GPU can serve.

### What you need to know
- For every token the cache holds a **key** and a **value** vector in every layer.
- Size `= 2 × tokens × layers × kv_heads × head_dim × batch × bytes_per`.
- Requests that start with the same text (a shared system prompt) can reuse its cache: **prefix caching**.
- An **LRU** cache evicts what was used least recently; `OrderedDict` with `move_to_end` helps.

### What you'll do
Run the first cell to compare the work with and without a cache. Then do both tasks.

## Task 1
Write `kv_bytes(tokens, layers, kv_heads, head_dim, batch=1, bytes_per=2)` using the formula above.

Write `max_batch(gpu_gb, weights_gb, tokens, layers, kv_heads, head_dim)`: how many sequences of that length fit in the GPU memory left after the weights. Here 1 GB is `1e9` bytes.

## Task 2
Write the class `PrefixCache(blocks, block_size)`, holding at most `blocks` blocks of `block_size` tokens.
- `store(tokens)` caches the **whole** blocks of the sequence; a partial last block is ignored.
- `lookup(tokens)` returns how many leading tokens are cached.
- A block counts only after the **same preceding tokens**, so key each block by everything up to its end.
- When full, evict the least recently used block, preferring the deepest ones of a sequence.
