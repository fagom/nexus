### What this is about
The big model is slow one token at a time, but can **check** several tokens in one pass. So a small **draft** model guesses a few ahead and the big one verifies them. You work out when this pays.

### What you need to know
- The big model accepts drafts from the first one until one is wrong; it then supplies the correct token itself.
- So a pass yields `accepted + 1` tokens: at least 1.
- With acceptance probability `p`, the chance of getting at least `i` drafts accepted is `p ** i`.
- Drafting is not free, which cuts into the gain.

### What you'll do
Run the first cell, which simulates the process. Then do both tasks.

## Task 1
Write `expected_tokens(k, p)`: the average number of tokens one pass produces when verifying `k` drafts. It is `1 + p + p² + … + p^k`.

**Check expects** your formula to match the simulation `run`; with `p = 0` it is 1, with `p = 1` it is `k + 1`.

## Task 2
Write `speedup(accept, draft_len, draft_cost)`: tokens per unit of time, where one big-model step costs 1 and each draft token costs `draft_cost`.

**Return** expected tokens (as in task 1) divided by `1 + draft_len × draft_cost`. A value below 1 means speculation makes things **slower**. Raise `ValueError` if `accept` is outside 0 to 1.
