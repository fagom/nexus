# %% [task] Harder: totals that add up
# Write `by_region(df)` for columns `region` (may be missing), `orders` and `visits`. Return a frame
# indexed by region with `orders`, `visits` and `rate` = orders / visits. Missing regions appear as
# `"unknown"`, and a region with no visits has a missing rate, not infinity.
# %% [starter]
def by_region(df):
    out = df.groupby("region")[["orders", "visits"]].sum()
    out["rate"] = out["orders"] / out["visits"]
    return out
# %% [solution]
import numpy as np

def by_region(df):
    out = df.assign(region=df["region"].fillna("unknown")).groupby("region")[["orders", "visits"]].sum()
    out["rate"] = out["orders"] / out["visits"].replace(0, np.nan)
    return out
# %% [check]
import pandas as pd
df = pd.DataFrame({"region": ["n", "n", None, "s"], "orders": [1, 2, 3, 1], "visits": [10, 10, 5, 0]})
out = by_region(df)
assert out["orders"].sum() == 7, "no rows may disappear"
assert out.loc["n", "rate"] == 0.15 and out.loc["unknown", "rate"] == 0.6
assert pd.isna(out.loc["s", "rate"])
