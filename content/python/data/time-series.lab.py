# %% [lab] 25 | Daily to weekly
# %%
import numpy as np, pandas as pd

days = pd.date_range("2026-01-05", periods=21, freq="D")
s = pd.Series(np.arange(1, 22), index=days)
s.resample("W").sum()
# %%
s.rolling(3).mean().head()
# %% [task] A leak-free feature
# Write `previous_mean(s, n)`: for each day, the mean of the **previous** `n` days (not including today).
# The first `n` entries are missing.
# %% [starter]
def previous_mean(s, n):
    return s.rolling(n).mean()
# %% [solution]
def previous_mean(s, n):
    return s.shift(1).rolling(n).mean()
# %% [check]
out = previous_mean(s, 3)
assert out.iloc[:3].isna().all(), "There is no history for the first 3 days"
assert out.iloc[3] == 2 and out.iloc[-1] == 19, "Today's value must not be part of today's feature"
