### What this is about
A model gives a score to every possible next token. How you pick from those scores decides whether answers are predictable or creative. You build the three controls every LLM API offers.

### What you need to know
- **Temperature** divides the scores before softmax: below 1 sharpens, above 1 flattens, 0 means always take the top one.
- **Top-k** keeps only the `k` most likely tokens.
- **Top-p** keeps the smallest set of most likely tokens whose probabilities add up to at least `p`.
- After removing tokens, **renormalise** so the rest add to 1.

### What you'll do
Run the first cell to see the probabilities for six tokens, then do both tasks.

## Task 1
Write `distribution(logits, temperature=1.0, top_k=None, top_p=None)` returning a probability for every token (0 for removed ones).

Apply in this order: temperature (0 gives 1.0 to the top token), softmax, top-k, top-p, renormalise.

**Check expects** for example that `top_p=0.5` leaves one token and `top_p=0.9` leaves three.

## Task 2
A stricter version with only `distribution(logits, temperature, top_p)`, handling the awkward cases:
- negative temperature raises `ValueError`
- temperature 0 puts everything on the largest logit
- huge logits such as 5000 must not overflow: subtract the largest before `exp`
- `logits` may arrive as a plain list

**Example:** probabilities `0.5, 0.3, 0.2` with `top_p = 0.8` become `0.625, 0.375, 0`.
