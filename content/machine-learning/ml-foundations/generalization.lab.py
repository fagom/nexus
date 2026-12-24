# %% [lab] 25 | See overfitting happen
# Fit polynomials of increasing degree and watch training and validation error part ways.
# %%
import numpy as np, matplotlib.pyplot as plt

rng = np.random.default_rng(3)
x = np.sort(rng.uniform(-1, 1, 40))
y = np.sin(3 * x) + rng.normal(0, 0.25, 40)
tr, va = np.arange(0, 40, 2), np.arange(1, 40, 2)
plt.scatter(x, y)
plt.show()
# %% [task] Pick the degree honestly
# Write `errors(degree)` returning `(train_mse, validation_mse)` for a polynomial fitted on the training
# indexes `tr` only, and `best_degree(max_degree)` returning the degree with the lowest validation error.
# %% [starter]
def errors(degree):
    return 0.0, 0.0

def best_degree(max_degree=12):
    return max_degree
# %% [hint]
# `np.polyfit(x[tr], y[tr], degree)` then `np.polyval(coefs, x[va])`.
# %% [solution]
def errors(degree):
    c = np.polyfit(x[tr], y[tr], degree)
    return tuple(float(np.mean((np.polyval(c, x[i]) - y[i]) ** 2)) for i in (tr, va))

def best_degree(max_degree=12):
    return min(range(1, max_degree + 1), key=lambda d: errors(d)[1])
# %% [check]
t1, v1 = errors(1)
c = np.polyfit(x[tr], y[tr], 1)
assert abs(t1 - np.mean((np.polyval(c, x[tr]) - y[tr]) ** 2)) < 1e-9, "Fit on tr, score on tr and va"
assert errors(10)[0] < errors(2)[0], "Training error falls with degree"
d = best_degree()
assert errors(d)[1] == min(errors(k)[1] for k in range(1, 13)), "Choose by validation error"
