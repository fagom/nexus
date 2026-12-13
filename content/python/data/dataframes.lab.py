# %% [lab] 25 | First DataFrame
# %%
import pandas as pd

df = pd.DataFrame({"item": ["pen", "book", "lamp", "pen"], "price": [2.0, 15.0, 30.0, 2.5], "qty": [10, 1, 2, 4]})
df
# %%
df.dtypes, df.describe().round(1)
# %%
pd.Series([1, 2], index=["a", "b"]) + pd.Series([10, 20], index=["b", "c"])
# %% [task] Add revenue and rank
# Write `with_revenue(df)` returning a **new** DataFrame with `revenue = price * qty`, sorted by revenue,
# highest first, with the index reset.
# %% [starter]
def with_revenue(df):
    return df
# %% [solution]
def with_revenue(df):
    return df.assign(revenue=df.price * df.qty).sort_values("revenue", ascending=False).reset_index(drop=True)
# %% [check]
out = with_revenue(df)
assert list(out.revenue) == [60.0, 20.0, 15.0, 10.0], out
assert list(out.index) == [0, 1, 2, 3], "Reset the index"
assert "revenue" not in df.columns, "Do not change the original"
