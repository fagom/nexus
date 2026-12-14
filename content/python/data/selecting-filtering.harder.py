# %% [task] Harder: the rows with unknown values
# Write `split(df, limit)` on column `spend`: return `(high, low, unknown)` where high is `spend >= limit`.
# Every row must be in exactly one of the three.
# %% [starter]
def split(df, limit):
    mask = df["spend"] >= limit
    return df[mask], df[~mask], df[df["spend"] == None]
# %% [solution]
def split(df, limit):
    unknown = df["spend"].isna()
    high = df["spend"] >= limit
    return df[high & ~unknown], df[~high & ~unknown], df[unknown]
# %% [check]
import pandas as pd, numpy as np
df = pd.DataFrame({"spend": [10.0, np.nan, 500.0, 100.0]})
high, low, unknown = split(df, 100)
assert high["spend"].tolist() == [500, 100]
assert low["spend"].tolist() == [10]
assert len(unknown) == 1 and len(high) + len(low) + len(unknown) == len(df)
