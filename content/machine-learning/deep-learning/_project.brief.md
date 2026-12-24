### What this is about
A language model predicts what comes next. You build a very small one that predicts the next **character**, train it and make it write, using the same steps a large model uses.

### What you need to know
- The **context** is the last `n` characters; the **target** is the one after.
- **One-hot** turns a character id into a vector of zeros with a single 1. `onehot(X)` in the starter does this.
- **Softmax** turns scores into probabilities; **cross-entropy** is `-log` of the probability given to the right answer.
- For this model the gradient is `H.T @ (p - target_onehot) / len(y)`.

### What you'll do
Run the first cell (`ids` is the text as numbers, `V` the number of distinct characters). Do tasks 1 to 3 in order; task 4 stands alone.

## Task 1
Write `examples(ids, n=3)` returning `(X, y)`. `X` has one row per window of `n` consecutive ids, and `y` the id that follows each window.

## Task 2
Write `train(X, y, steps=200, lr=1.0)`. Start with a weight matrix `W` of zeros, shape `(n*V, V)`. Each step: scores `H @ W` (where `H = onehot(X)`), softmax, record the mean cross-entropy, then step `W` down the gradient.

**Return** `(W, losses)`. **Check expects** the first loss to be `log(V)` (a model that knows nothing) and the last below 0.6.

## Task 3
Write `generate(W, prompt, length, n=3)`: repeat `length` times, take the last `n` characters, predict the most likely next one and append it. Return the whole string.

**Check expects** every four-character run of the output to appear in the training text.

## Task 4
**Perplexity** measures how surprised a model is; lower is better. Write `perplexity(tokens, counts, vocab)`.

- `counts[prev][next]` says how often `next` followed `prev`; either may be missing.
- Use **add-one smoothing**: probability `= (count + 1) / (row total + len(vocab))`.
- **Return** `exp` of the average `-log probability` over each adjacent pair.
- Raise `ValueError` for fewer than two tokens or a token not in `vocab`.
