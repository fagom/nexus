# %% [lab] 30 | Detect a shifting distribution
# %%
import numpy as np

rng = np.random.default_rng(0)
reference = rng.normal(0, 1, 5000)
same, shifted = rng.normal(0, 1, 5000), rng.normal(0.6, 1.3, 5000)
reference.mean().round(2), shifted.mean().round(2)
# %% [task] Population stability index
# Write `psi(ref, cur, bins=10)`: bin edges are the quantiles of `ref` (outer bins open ended), and
# `psi = Σ (c - r) · ln(c / r)` over bin fractions, using at least `1e-6` for empty bins.
# %% [starter]
def psi(ref, cur, bins=10):
    return 0.0
# %% [solution]
def psi(ref, cur, bins=10):
    edges = np.quantile(ref, np.linspace(0, 1, bins + 1))[1:-1]
    frac = lambda x: np.clip(np.bincount(np.searchsorted(edges, x), minlength=bins) / len(x), 1e-6, None)
    r, c = frac(ref), frac(cur)
    return float(np.sum((c - r) * np.log(c / r)))
# %% [check]
assert psi(reference, reference) < 1e-9
assert psi(reference, same) < 0.02, psi(reference, same)
assert psi(reference, shifted) > 0.2
assert np.isfinite(psi(reference, shifted + 100))
