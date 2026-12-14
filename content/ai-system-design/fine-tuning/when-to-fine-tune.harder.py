# %% [task] Harder: does tuning pay for itself?
# Write `breakeven(monthly_requests, large_cost, small_cost, tuning_cost, monthly_upkeep)` returning the
# number of whole months until the savings cover the tuning cost, or `None` if they never do.
# %% [starter]
def breakeven(monthly_requests, large_cost, small_cost, tuning_cost, monthly_upkeep):
    return tuning_cost / (monthly_requests * large_cost)
# %% [solution]
import math

def breakeven(monthly_requests, large_cost, small_cost, tuning_cost, monthly_upkeep):
    saving = monthly_requests * (large_cost - small_cost) - monthly_upkeep
    return math.ceil(tuning_cost / saving) if saving > 0 else None
# %% [check]
assert breakeven(1_000_000, 0.01, 0.002, 20_000, 1000) == 3
assert breakeven(1_000_000, 0.01, 0.002, 14_000, 1000) == 2
assert breakeven(1000, 0.01, 0.002, 20_000, 1000) is None, "upkeep exceeds the saving"
assert breakeven(10**6, 0.002, 0.01, 1, 0) is None
