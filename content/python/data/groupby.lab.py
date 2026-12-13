# %% [lab] 30 | Sales by region
# %%
import pandas as pd

sales = pd.DataFrame({"region": ["n", "s", "n", "s", "n"], "month": [1, 1, 2, 2, 2], "amount": [10, 20, 30, 5, 15]})
sales.groupby("region").agg(total=("amount", "sum"), orders=("amount", "count"))
# %%
sales.pivot_table(index="region", columns="month", values="amount", aggfunc="sum", fill_value=0)
# %% [task] Share of region
# Write `add_share(df)` returning a copy with `share`: each row's amount divided by its region's total.
# %% [starter]
def add_share(df):
    return df.assign(share=0.0)
# %% [solution]
def add_share(df):
    return df.assign(share=df.amount / df.groupby("region").amount.transform("sum"))
# %% [check]
out = add_share(sales)
assert len(out) == len(sales), "Keep every row"
assert abs(out.share.iloc[0] - 10 / 55) < 1e-9 and abs(out.groupby("region").share.sum() - 1).max() < 1e-9
