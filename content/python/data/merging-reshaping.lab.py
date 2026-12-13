# %% [lab] 30 | Join and reshape
# %%
import pandas as pd

orders = pd.DataFrame({"order": [1, 2, 3], "cust": ["a", "b", "z"], "amount": [50, 70, 20]})
custs = pd.DataFrame({"cust": ["a", "b", "c"], "city": ["Pune", "Delhi", "Goa"]})
orders.merge(custs, on="cust", how="outer", indicator=True)
# %%
wide = pd.DataFrame({"city": ["Pune", "Goa"], "jan": [1, 2], "feb": [3, 4]})
wide.melt(id_vars="city", var_name="month", value_name="sales")
# %% [task] Revenue by city
# Write `by_city(orders, custs)` returning a Series of total amount per city, highest first. Orders whose
# customer is unknown count under `"unknown"`.
# %% [starter]
def by_city(orders, custs):
    return pd.Series(dtype=int)
# %% [solution]
def by_city(orders, custs):
    joined = orders.merge(custs, on="cust", how="left", validate="many_to_one")
    return joined.fillna({"city": "unknown"}).groupby("city").amount.sum().sort_values(ascending=False)
# %% [check]
out = by_city(orders, custs)
assert out.to_dict() == {"Delhi": 70, "Pune": 50, "unknown": 20}, out.to_dict()
assert list(out.index) == ["Delhi", "Pune", "unknown"], "Highest first"
