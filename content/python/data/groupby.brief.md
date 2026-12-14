### What this is about
"Total per region" is the everyday question of data analysis. `groupby` splits rows into groups and summarises each, and it can silently drop rows with a missing key.

### What you need to know
- `df.groupby("region")[columns].sum()` gives one row per group.
- `.transform("sum")` gives the group's total **on every original row**.
- `groupby` drops missing keys by default: fill them first.
- Dividing by zero gives infinity; replace 0 with `NaN` before dividing.

### What you'll do
Run the first cells to see an aggregate and a pivot table. Then do both tasks.

## Task 1
Write `add_share(df)` returning a copy with a `share` column: the row's `amount` divided by its region's total. All rows stay.

## Task 2
Write `by_region(df)` for columns `region`, `orders`, `visits`.

**Return** a frame indexed by region with summed `orders` and `visits`, and `rate = orders / visits`. Missing regions are grouped as `"unknown"`, and a region with no visits has a missing rate.
