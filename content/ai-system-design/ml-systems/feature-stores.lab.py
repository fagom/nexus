# %% [lab] 35 | Point-in-time joins
# %%
import pandas as pd

events = pd.DataFrame({"user": ["a", "a", "b"], "ts": pd.to_datetime(["2026-01-03", "2026-01-10", "2026-01-05"]),
                       "label": [0, 1, 0]})
features = pd.DataFrame({"user": ["a", "a", "a", "b"],
                         "ts": pd.to_datetime(["2026-01-01", "2026-01-08", "2026-01-12", "2026-01-06"]),
                         "orders": [1, 4, 9, 2]})
events.merge(features, on="user", suffixes=("", "_feature"))
# %% [task] No peeking at the future
# Write `training_set(events, features)`: each event gets the latest `orders` value recorded **at or before**
# its time (missing if none), keeping the events' order.
# %% [starter]
def training_set(events, features):
    return events.merge(features.drop_duplicates("user", keep="last")[["user", "orders"]], on="user", how="left")
# %% [hint]
# `pd.merge_asof` with `by="user"`; both sides must be sorted by time.
# %% [solution]
def training_set(events, features):
    left = events.assign(_row=range(len(events))).sort_values("ts")
    out = pd.merge_asof(left, features.sort_values("ts"), on="ts", by="user", direction="backward")
    return out.sort_values("_row").drop(columns="_row").reset_index(drop=True)
# %% [check]
out = training_set(events, features)
assert list(out.user) == ["a", "a", "b"] and list(out.label) == [0, 1, 0]
assert out.orders.iloc[0] == 1 and out.orders.iloc[1] == 4, f"Used a value from the future: {list(out.orders)}"
assert pd.isna(out.orders.iloc[2]), "b had no feature yet on 5 January"
