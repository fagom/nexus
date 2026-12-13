# %% [lab] 25 | Parsing untrustworthy input
# The sandbox has a writable temporary directory.
# %%
import json, csv, pathlib

path = pathlib.Path("/tmp/orders.csv")
path.write_text("id,qty\nA,2\nB,two\nC,5\n")
with path.open() as f:
    rows = list(csv.DictReader(f))
rows
# %%
try:
    int("two")
except ValueError as e:
    print("could not convert:", e)
# %% [task] Load what is valid, report the rest
# Write `load(rows)` returning `(total, errors)`: the sum of valid `qty` values and the list of ids whose
# `qty` is not a whole number.
# %% [starter]
def load(rows):
    return sum(int(r["qty"]) for r in rows), []
# %% [solution]
def load(rows):
    total, errors = 0, []
    for r in rows:
        try:
            total += int(r["qty"])
        except (ValueError, TypeError):
            errors.append(r["id"])
    return total, errors
# %% [check]
assert load(rows) == (7, ["B"]), f"expected (7, ['B']), got {load(rows)}"
assert load([{"id": "Z", "qty": None}]) == (0, ["Z"]), "A missing value is an error too"
