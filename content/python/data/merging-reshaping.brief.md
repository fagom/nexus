### What this is about
Data lives in several tables. **Joining** them is routine, and a duplicated key on one side silently multiplies your totals.

### What you need to know
- `left.merge(right, on=key, how="left")` keeps every left row.
- Unmatched rows get missing values: fill them.
- `validate="many_to_one"` raises if the right side has duplicate keys.
- `melt` turns columns into rows.

### What you'll do
Run the first cells to see an outer join and a melt. Then do both tasks.

## Task 1
Write `by_city(orders, custs)`: join on `cust` and return a Series of total `amount` per `city`, highest first. Orders from unknown customers count as `"unknown"`.

## Task 2
Write `join(orders, customers)` on `customer_id`, keeping every order in order. Raise `ValueError` if `customers` lists an id twice. Unmatched orders get `segment = "unknown"`.
