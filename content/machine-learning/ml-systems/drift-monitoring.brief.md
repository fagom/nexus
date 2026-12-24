### What this is about
A model learns from last month's data; the world keeps changing. Accuracy labels arrive late, so you watch the **inputs**: has their distribution moved? The usual measure is PSI.

### What you need to know
- **Population stability index**: `sum((c - r) × ln(c / r))` over bins, where `r` and `c` are the share of reference and current data in each.
- Rule of thumb: under 0.1 stable, over 0.2 investigate.
- Bin edges at **quantiles** of the reference put equal shares in each bin.
- A zero share would break the logarithm: use at least `1e-6`.

### What you'll do
Run the first cell: a reference sample, a similar one and a shifted one. Then do both tasks.

## Task 1
Write `psi(ref, cur, bins=10)` for numbers. Take the inner edges from `np.quantile(ref, ...)`, leave the outer bins open-ended (`np.searchsorted` and `np.bincount` do this), and apply the formula.

**Check expects** near 0 for identical data, under 0.02 for a similar sample and over 0.2 for the shifted one.

## Task 2
Write `psi(reference, current)` for **categories**. Count every value seen on either side, with `None` (missing) as a category of its own. Raise `ValueError` if either list is empty.
