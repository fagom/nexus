# %% [task] Harder: is the split broken?
# Write `ratio_ok(control, treatment, expected=0.5)`: chi-square test of the observed assignment against
# the expected treatment share; return False when the statistic exceeds 10.83 (p < 0.001). No users is
# False.
# %% [starter]
def ratio_ok(control, treatment, expected=0.5):
    return abs(control - treatment) < 1000
# %% [solution]
def ratio_ok(control, treatment, expected=0.5):
    n = control + treatment
    if n == 0:
        return False
    et, ec = n * expected, n * (1 - expected)
    return (treatment - et) ** 2 / et + (control - ec) ** 2 / ec <= 10.83
# %% [check]
assert ratio_ok(50_000, 50_300)
assert not ratio_ok(50_000, 51_500)
assert not ratio_ok(10, 40), "a small count can be badly skewed"
assert ratio_ok(90_100, 9_900, expected=0.1)
assert not ratio_ok(0, 0)
