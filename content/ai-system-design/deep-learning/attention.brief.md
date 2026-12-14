### What this is about

In a language model, each word looks at the other words to work out what it means. In *"the server crashed because **it** ran out of memory"*, the word "it" has to look back at "server". That looking is **attention**. Here you write it yourself, in about ten lines of NumPy, and then see which tokens look at which.

### What you need to know

- Each token has three vectors: a **query** (what it is looking for), a **key** (what it offers to be matched on) and a **value** (what it passes on). `Q`, `K` and `V` each hold one row per token.
- `Q @ K.T` gives a score for every pair of tokens. Divide by `sqrt(d)`, where `d` is the vector size, so scores don't grow with `d`.
- **Softmax** turns a row of scores into weights that add up to 1: `exp(x) / exp(x).sum()`.
- A text generator must not look at words that come later. This rule is the **causal mask**.

### What you'll do

Run the first cell to create random `Q`, `K` and `V` for 5 tokens with vectors of size 8. Then complete the two tasks. **Check** runs tests on your function and tells you which one failed.

## Task 1
Complete `attention(Q, K, V, causal=False)`. The starter gives every token the same weight; replace that with real attention.

**Return** `(output, weights)`: `weights` is 5 × 5, where row *i* says how much token *i* looks at each token, and `output` is `weights @ V`.

**Steps:** score with `Q @ K.T / sqrt(d)`, then if `causal` is true hide the later tokens, then apply softmax to each row.

**Check expects:**
- every row of `weights` adds up to 1
- with `causal=True`, everything above the diagonal is exactly 0
- no `nan` when the scores are very large (try `Q * 1000`). Subtracting each row's largest score before `exp` changes nothing mathematically and prevents overflow.

## Task 2
Real batches mix short and long sentences, padded to one length. A token must not attend to padding.

Write `attention_weights(scores, lengths)`. `scores` has shape `(batch, queries, keys)`. `lengths[b]` is how many keys in row `b` of the batch are real; the rest are padding.

**Return** softmax weights of the same shape, with exactly 0 at every padded key.

**Example:** with 4 keys and `lengths = [4, 2]`, the first sentence uses all four, and the second puts all its weight on the first two.

**Check expects:** rows adding up to 1, zeros on padding, and finite results for scores around 1000.
