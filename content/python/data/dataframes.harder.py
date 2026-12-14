# %% [task] Harder: refuse a broken file
# Write `load_amounts(df)`: `df` has text columns `id` and `amount`. Return a copy with numeric `amount`
# and the unreadable rows removed. Raise `ValueError` if a column is missing, an `id` repeats, or more
# than 20% of amounts are unreadable.
# %% [starter]
import pandas as pd

def load_amounts(df):
    df["amount"] = df["amount"].astype(float)
    return df
# %% [solution]
import pandas as pd

def load_amounts(df):
    if not {"id", "amount"} <= set(df.columns):
        raise ValueError("missing column")
    if df["id"].duplicated().any():
        raise ValueError("duplicate id")
    out = df.copy()
    out["amount"] = pd.to_numeric(out["amount"], errors="coerce")
    bad = out["amount"].isna().sum()
    if bad > 0.2 * len(out):
        raise ValueError(f"{bad} unreadable amounts")
    return out.dropna(subset=["amount"])
# %% [check]
import pandas as pd
src = pd.DataFrame({"id": list("abcde"), "amount": ["1", "2.5", "n/a", "4", "5"]})
out = load_amounts(src)
assert out["amount"].tolist() == [1, 2.5, 4, 5] and src["amount"].iloc[2] == "n/a", "do not change the input"
for bad in [src.drop(columns="id"), src.assign(id="x"), src.assign(amount=["x", "y", "3", "4", "5"])]:
    try:
        load_amounts(bad)
        raise AssertionError("should have refused")
    except ValueError:
        pass
