### What this is about
A large language model is one **transformer block** repeated many times. You assemble a block from its parts, then work out how much GPU memory a model needs before you try to run it.

### What you need to know
- **Layer norm** rescales each token's vector to mean 0 and spread 1.
- A **residual** connection adds a layer's output to its input: `x + layer(x)`. **Pre-norm** applies layer norm to the layer's input first.
- The **MLP** here is `relu(z @ W1) @ W2`.
- The **KV cache** stores a key and a value per token, per layer, per head: `2 × batch × seq × layers × heads × head_dim` numbers.

### What you'll do
Run the first cell. It gives you 6 tokens of size 16, the MLP weights and a ready-made causal `self_attention`. Then do both tasks.

## Task 1
Write `layer_norm(x)`: subtract the mean and divide by the standard deviation over the last axis (add a tiny number to avoid dividing by zero).

Write `block(x)`:
1. `h = x + self_attention(layer_norm(x))`
2. return `h + mlp(layer_norm(h))`

**Check expects** exactly that arrangement, and that changing a later token never changes earlier outputs.

## Task 2
Write `memory_gb(params, batch, seq, layers, heads, head_dim, bytes_per=2)`: the memory for the weights (`params` numbers) **plus** the KV cache, in GiB (divide bytes by `2**30`).

Write `max_batch(budget_gb, params, seq, layers, heads, head_dim, bytes_per=2)`: the largest whole batch that fits in the budget, or 0 if even the weights do not fit.

**Idea:** subtract the weights from the budget, then see how many sequences' worth of cache fit in what is left.
