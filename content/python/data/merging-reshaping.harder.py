# %% [task] Harder: a join that cannot inflate totals
# Write `join(orders, customers)` on `customer_id`, keeping every order. Raise `ValueError` if a customer
# id appears twice in `customers`; unmatched orders get `segment` `"unknown"`.
# %% [starter]
def join(orders, customers):
    return orders.merge(customers, on="customer_id")
# %% [solution]
def join(orders, customers):
    if customers["customer_id"].duplicated().any():
        raise ValueError("duplicate customer")
    out = orders.merge(customers, on="customer_id", how="left", validate="many_to_one")
    return out.fillna({"segment": "unknown"})
# %% [check]
import pandas as pd
orders = pd.DataFrame({"customer_id": [1, 1, 9], "amount": [5, 5, 7]})
customers = pd.DataFrame({"customer_id": [1, 2], "segment": ["gold", "new"]})
out = join(orders, customers)
assert len(out) == 3 and out["amount"].sum() == 17
assert out["segment"].tolist() == ["gold", "gold", "unknown"]
try:
    join(orders, pd.DataFrame({"customer_id": [1, 1], "segment": ["a", "b"]}))
    raise AssertionError("duplicates must be rejected")
except ValueError:
    pass
