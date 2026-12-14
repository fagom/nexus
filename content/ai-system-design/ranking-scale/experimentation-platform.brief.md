### What this is about
A platform running hundreds of experiments must split users consistently and independently, and detect small effects without waiting months.

### What you need to know
- Hashing `experiment + user` gives a stable, repeatable assignment with nothing stored.
- Turn hash bytes into a number from 0 to 1 and compare with the share.
- **CUPED** removes noise explained by behaviour before the experiment: `post - θ × (pre - mean(pre))`, `θ = cov(post, pre) / var(pre)`.

### What you'll do
Run the first cell: spend before and during an experiment, with a real effect of 0.5. Then do both tasks.

## Task 1
Write `assign(user_id, experiment, share=0.5)` returning `"treatment"` or `"control"` from a `hashlib` hash of both.

Write `cuped(post, pre)` with the formula above.

**Check expects** the same mean, under a fifth of the variance, and the effect still visible.

## Task 2
Write `assign(user, experiment, share)` for string user ids, with the same rules. Raising `share` from 0.1 to 0.5 must keep everyone already in treatment there, which comparing one hash number to `share` gives you.
