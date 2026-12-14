# %% [task] Harder: a baseline that cannot see the future
# Write `baseline(series, window=3)`: for each day in a daily series, the median of the **previous**
# `window` calendar days. Missing days count as unknown, not zero, and at least two known days are needed.
# %% [starter]
def baseline(series, window=3):
    return series.rolling(window).median()
# %% [solution]
def baseline(series, window=3):
    daily = series.sort_index().asfreq("D")
    return daily.shift(1).rolling(window, min_periods=2).median()
# %% [check]
import pandas as pd
idx = pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-03", "2026-01-06", "2026-01-07"])
s = pd.Series([1, 3, 100, 5, 7], index=idx)
b = baseline(s)
assert b.loc["2026-01-03"] == 2, "only the earlier days"
assert b.loc["2026-01-04"] == 3
assert pd.isna(b.loc["2026-01-06"]), "one known day is not enough"
assert len(b) == 7, "gaps are days too"
