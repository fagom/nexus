### What this is about
A new model converts at 11.5% against 10%. Real, or luck? You run the standard test, work out how many users you need, and check the experiment itself is not broken.

### What you need to know
- **p-value**: how often a gap this big would appear by chance if there were no real difference. Small means probably real.
- The **pooled rate** is total conversions over total users; the standard error is `sqrt(pool × (1 - pool) × (1/n_a + 1/n_b))`.
- `NormalDist().cdf(z)` and `.inv_cdf(prob)` convert between z-scores and probabilities.
- **Sample ratio mismatch**: a 50/50 test that arrives 48/52 has a bug.

### What you'll do
Run the first cell to simulate both groups. Then do both tasks.

## Task 1
Write `p_value(conv_a, n_a, conv_b, n_b)`, two-sided: `z = |rate_b - rate_a| / standard_error`, `p = 2 × (1 - cdf(z))`.

Write `sample_size(p, lift, alpha=0.05, power=0.8)`, users per group, rounded up:
`n = (z(1 - alpha/2) + z(power))² × (p(1-p) + q(1-q)) / lift²`, with `q = p + lift`.

## Task 2
Write `ratio_ok(control, treatment, expected=0.5)`, where `expected` is the treatment's intended share.

Chi-square: sum `(observed - expected_count)² / expected_count` over the two groups. **Return** False if it exceeds 10.83, or if there are no users.
