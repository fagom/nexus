### What this is about
A **DataFrame** is a table with named columns, pandas' main object. You derive a column and sort, then refuse to load a broken file.

### What you need to know
- `df.price * df.qty` multiplies row by row.
- `df.assign(name=...)` returns a new frame.
- `sort_values(column, ascending=False)` and `reset_index(drop=True)`.
- `pd.to_numeric(series, errors="coerce")` turns unreadable values into missing ones.

### What you'll do
Run the first cells to look at a table. Then do both tasks.

## Task 1
Write `with_revenue(df)` returning a **new** frame with `revenue = price × qty`, highest first, index 0, 1, 2...

## Task 2
Write `load_amounts(df)`, with text columns `id` and `amount`. Raise `ValueError` if:
- either column is missing
- an `id` appears twice
- more than 20% of amounts are not numbers

Otherwise return a copy with numeric `amount` and the unreadable rows removed. Leave the input unchanged.
