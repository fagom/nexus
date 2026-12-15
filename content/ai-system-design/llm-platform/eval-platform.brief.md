### What this is about
Model B scores a few points higher than A on 200 cases. Is that real? A **bootstrap** answers without formulas: resample the cases many times and see how much the difference moves.

### What you need to know
- **Paired** comparison: both models ran the same cases, so work with `b - a` per case.
- Resample cases **with replacement**, take the mean each time.
- The 2.5th and 97.5th percentiles give a 95% **interval**.
- If the interval includes 0, you cannot tell them apart.

### What you'll do
Run the first cell for two sets of pass/fail results. Then do both tasks.

## Task 1
Write `bootstrap(a, b, n=2000, seed=0)` returning `(low, high)`, using `np.random.default_rng(seed)`.

Write `verdict(a, b)`: `"better"` if the whole interval is above 0, `"worse"` if below, else `"unclear"`.

## Task 2
Write `diff_interval(a, b, trials=2000, seed=0)` for plain **lists**: the same interval, but raise `ValueError` for unequal lengths or no cases. The same seed must give the same answer.
