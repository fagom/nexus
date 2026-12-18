## 1
### Join: on a key

Picture a **wedding**. The family has a *guest list* (names and phone numbers) and the caterer has the *meal orders* (guest number, veg or non-veg, allergies). On the day, someone must match every order to the right guest to put the right plate at the right seat. Some guests never ordered; one order carries a guest number that isn't on the list. Data work is full of this: the orders table knows `customer_id` but not the customer's name or city; those live in a customers table. **Merging** (joining) stitches two tables into one by matching a **key** column. It is the pandas version of SQL's `JOIN`, and the most common source of silent, hard-to-spot bugs in analysis, so we'll go slowly.

The caption: *"`orders.merge(customers, on="customer_id", how="left")`"*. The picture shows one box: `orders`.

### Two tables

```python
import pandas as pd

orders = pd.DataFrame({
    "order_id":    [1, 2, 3, 4],
    "customer_id": [10, 11, 10, 99],
    "amount":      [250, 300, 120, 80],
})
customers = pd.DataFrame({
    "customer_id": [10, 11, 12],
    "name":        ["Asha", "Bala", "Chitra"],
    "city":        ["Pune", "Delhi", "Pune"],
})
```

Notice what doesn't match: customer **99** has an order but isn't in the customers table; customer **12** (Chitra) is a customer with no orders. Different join types treat these two cases differently, and that is the entire subject.

### The merge call

```python
merged = orders.merge(customers, on="customer_id", how="left")
print(merged)
#    order_id  customer_id  amount  name   city
# 0         1           10     250  Asha   Pune
# 1         2           11     300  Bala  Delhi
# 2         3           10     120  Asha   Pune
# 3         4           99      80   NaN    NaN
```

Read it as: "for every row of `orders` (the left table), find the row in `customers` whose `customer_id` matches, and bring its columns along." Customer 10 matched twice because two orders belong to Asha, so her details are repeated on both rows. Order 4 has no matching customer, so its `name` and `city` are `NaN`.

### The four kinds of join

The `how` argument decides which rows survive:

| `how=` | Keeps | Rows here | Typical use |
|---|---|---|---|
| **`"inner"`** (default) | Only keys present in **both** tables | 3 (orders 1, 2, 3) | You only care about matched records |
| **`"left"`** | **All** rows of the left table; right-side columns `NaN` if no match | 4 | "Keep every order, add customer info where known" (the usual choice) |
| **`"right"`** | All rows of the right table | 4 (orders 1, 2, 3, plus Chitra with no order) | The mirror of left |
| **`"outer"`** | Everything from both tables | 5 | Reconciliation: find what's missing on either side |

Picture two overlapping circles of keys:

```
 orders keys {10, 11, 99}          customers keys {10, 11, 12}
        ┌──────────────────┬────────────────┐
        │ 99 only in left  │ 10, 11 in both │ 12 only in right
        └──────────────────┴────────────────┘
 inner = the middle      left = left circle     right = right circle     outer = both circles
```

You can verify the counts in code: `orders.merge(customers, on="customer_id", how=h).shape` gives `(3, 5)`, `(4, 5)`, `(4, 5)` and `(5, 5)` for inner, left, right and outer. The **default is inner**, which silently drops order 4: a classic way to lose rows without noticing. Always choose `how` on purpose.

### Auditing a merge with `indicator`

To see where each row came from, ask pandas to label them:

```python
audit = orders.merge(customers, on="customer_id", how="outer", indicator=True)
print(audit[["order_id", "customer_id", "name", "_merge"]])
#    order_id  customer_id    name      _merge
# 0       1.0           10    Asha        both
# 1       3.0           10    Asha        both
# 2       2.0           11    Bala        both
# 3       NaN           12  Chitra  right_only
# 4       4.0           99     NaN   left_only
```

The `_merge` column says `both`, `left_only` or `right_only`. This is the quickest way to find **orphan records**: orders pointing to unknown customers (`left_only`, order 4) and customers who never ordered (`right_only`, Chitra). Notice that `order_id` became a float (1.0, 2.0, NaN) because the right-only row has no order id: a missing value forces float, as in the dataframes lesson.

### Keys with different names, several keys

```python
c = pd.DataFrame({"cid": [10, 11], "nm": ["A", "B"]})
orders.merge(c, left_on="customer_id", right_on="cid", how="inner")   # both key columns are kept
orders.merge(other, on=["customer_id", "month"])                       # match on a combination
```

When both tables have a non-key column with the same name, pandas keeps both and adds suffixes:

```python
a = pd.DataFrame({"id": [1, 2], "x": [1, 2]})
b = pd.DataFrame({"id": [1, 2], "x": [3, 4]})
print(a.merge(b, on="id").columns.tolist())                              # ['id', 'x_x', 'x_y']
print(a.merge(b, on="id", suffixes=("_old", "_new")).columns.tolist())   # ['id', 'x_old', 'x_new']
```

Choose meaningful `suffixes`; `x_x` and `x_y` are a code smell.

### The big danger: the many-to-many explosion

Merges multiply rows when keys repeat. Each customer should appear **once** in the customers table (the key is *unique* there). Suppose a data-entry slip puts Asha in the table twice:

```python
dup_customers = pd.concat([customers, customers.iloc[[0]]], ignore_index=True)
bad = orders.merge(dup_customers, on="customer_id", how="left")
print(len(orders), len(bad))                    # 4 6
print(orders["amount"].sum(), bad["amount"].sum())    # 750 1120
```

Asha has two orders and two customer rows, so each of her orders matches twice: 2 × 2 = 4 rows instead of 2, and revenue becomes **1,120 instead of 750**. No error, no warning, a wrong total in the report. This is the single most expensive merge bug. The defence is to **declare the expected relationship**:

```python
orders.merge(customers, on="customer_id", validate="many_to_one")   # fine: many orders → one customer
orders.merge(dup_customers, on="customer_id", validate="many_to_one")
# MergeError: Merge keys are not unique in right dataset; not a many-to-one merge.
```

| `validate=` | Promises |
|---|---|
| `"one_to_one"` | Keys unique on both sides |
| `"one_to_many"` | Unique on the left only |
| `"many_to_one"` | Unique on the right only (orders → customers) |
| `"many_to_many"` | No check (rarely what you want) |

Also assert row counts after a left join: `assert len(merged) == len(orders)` when the right side should be unique. These two habits turn a silent wrong answer into a loud error.

### `join`: merge on the index

`DataFrame.join` is a shorthand that matches on the **index**:

```python
orders.set_index("customer_id").join(customers.set_index("customer_id"), how="left")
```

It keeps the key as the index. Most people use `merge` for clarity and `join` when both tables are already indexed by their key.

### Reading the diagram

One box: `orders`. **The orders table is the one you want to enrich, so it's the left side of the join; the later boxes bring in the customers, and the join type decides what happens to orders that find no match.** Say how many rows `how="inner"` returns for these two tables, and which order it loses.

### What an interviewer will push on

*"What are the join types and when do you use each?"* "Inner keeps keys in both tables, left keeps all left rows with NaN for unmatched right columns, right is the mirror, and outer keeps everything; I default to a left join to keep the main table intact and use `indicator=True` with an outer join to audit unmatched records."

*"What can go wrong with a merge?"* "Duplicate keys multiply rows, so totals inflate silently; inner joins drop unmatched rows; and key columns with different types or whitespace fail to match. I pass `validate='many_to_one'`, compare row counts before and after, and normalise keys first."

> **New words**
> - **Merge / join:** combine tables by matching key values.
> - **Key:** the column(s) used to match rows.
> - **Inner / left / right / outer:** which unmatched rows are kept.
> - **`indicator`:** adds a column showing where each row came from.
> - **Orphan record:** a row whose key has no match.
> - **Many-to-one:** many rows on the left, one on the right per key.
> - **`validate`:** checks the key relationship you expect.
> - **Suffix:** text added to disambiguate same-named columns.

### Check yourself

**1. Which join type keeps every order even if the customer is unknown?**
A left join with `orders` on the left.

**2. Why does a duplicate customer row inflate revenue?**
Each matching order is repeated once per duplicate, so its amount is counted twice.

## 2
### Stack: concat

The caption: *"Append tables with the same columns."* The picture adds `merge on key` and `customers`: `orders → merge on key → customers`.

### Merge is sideways; concat is stacking

Merging adds **columns** by matching rows. **Concatenation** simply **stacks** tables. Think of January's sales sheet and February's sheet: same columns, different rows. To get the year, you put one under the other. That's `pd.concat`.

```python
jan = pd.DataFrame({"item": ["chai", "vada"],   "qty": [2, 3]})
feb = pd.DataFrame({"item": ["chai", "jalebi"], "qty": [4, 1]})

both = pd.concat([jan.assign(month="Jan"), feb.assign(month="Feb")], ignore_index=True)
print(both)
#      item  qty month
# 0    chai    2   Jan
# 1    vada    3   Jan
# 2    chai    4   Feb
# 3  jalebi    1   Feb
```

Three habits visible here:

1. **Tag the source** (`assign(month="Jan")`) before stacking, or you lose which rows came from which table
2. **`ignore_index=True`** renumbers the rows 0..n−1. Without it the index repeats (`[0, 1, 0, 1]`), which causes trouble for any later `loc[0]` or merge
3. Pass a **list** of tables, so you can stack many at once, e.g. `pd.concat([pd.read_csv(f) for f in files], ignore_index=True)`

Never build a big table by calling `concat` or `append` inside a loop on the growing result (each call copies everything, so cost grows quadratically). Collect the pieces in a list and call `concat` **once**.

### What happens when columns differ

`concat` aligns by **column name**; missing columns are filled with `NaN`:

```python
feb2 = feb.rename(columns={"qty": "q"})
print(pd.concat([jan, feb2]).shape)       # (4, 3)    three columns: item, qty, q, with NaNs where absent
```

Four rows, but now three columns, `qty` empty for the February rows and `q` empty for January's. That's almost never intended: it usually means a column was **renamed or misspelt** in one source. Check `df.columns` for each piece first, or use `join="inner"` to keep only the shared columns. A guard: `assert set(jan.columns) == set(feb.columns)`.

### Stacking sideways (`axis=1`)

```python
pd.concat([jan, customers], axis=1).shape       # (3, 5)
```

`axis=1` places tables **side by side, aligned by index** (not by any key), padding with NaN where the indexes don't match. It's an index-alignment tool; for key-based matching use `merge`. Mixing the two up is a frequent mistake.

### Append-style workflows

| Task | Use |
|---|---|
| Many monthly files with the same layout | `pd.concat` of the loaded files |
| Add a few new rows | Build a small DataFrame and `concat` |
| Deduplicate after stacking overlapping extracts | `concat` then `drop_duplicates(subset=key, keep="last")` (the cleaning lesson) |
| Compare two versions of a table | `merge(..., how="outer", indicator=True)` |
| Many files too big for memory | Process each file (aggregate), then `concat` the *small* results |

### Checking the stack

Verify what you expect after combining:

```python
assert len(both) == len(jan) + len(feb)                 # no rows lost or invented
assert both["month"].value_counts().to_dict() == {"Jan": 2, "Feb": 2}
assert not both.columns.duplicated().any()
```

Also check dtypes: if one file reads `qty` as integer and another as text (a stray "N/A"), the stacked column becomes `object`, and sums fail or concatenate strings.

### `merge` versus `concat`: choosing

| You have | You want | Use |
|---|---|---|
| Two tables sharing a **key** but different information | One wider table | `merge` |
| Two tables with the **same columns** and different rows | One taller table | `concat` (axis 0) |
| Two pieces with the **same rows** in the same order and different columns | Side by side | `concat(axis=1)` (or `join` on the index) |

### Reading the diagram

Three boxes: `orders`, `merge on key` and `customers`. **The orders table and the customers table meet in the middle box, where the key decides which rows are paired; concat is the sibling operation that stacks tables with the same columns instead of matching them.** Say which function you would use to combine twelve monthly CSVs, and what you'd add first.

### What an interviewer will push on

*"What is the difference between `merge` and `concat`?"* "`merge` combines tables horizontally by matching key values, like a SQL join, while `concat` stacks tables along an axis, normally vertically, aligning on column names; I use `merge` to enrich and `concat` to append similar tables."

*"Why not append rows to a DataFrame in a loop?"* "Each append copies the whole table, making the loop quadratic; I collect rows or small frames in a list and call `pd.concat` once."

> **New words**
> - **Concatenate:** stack tables along an axis.
> - **`ignore_index`:** renumber the combined rows.
> - **`axis`:** direction of the operation (0 vertical, 1 horizontal).
> - **Alignment:** matching rows or columns by label.
> - **`assign`:** adds columns (here to tag the source).
> - **Schema drift:** columns changing between files.
> - **Quadratic cost:** cost growing with the square of the size.
> - **Union:** all rows from several tables.

### Check yourself

**1. Why call `assign(month=...)` before `concat`?**
Otherwise you can't tell which source each stacked row came from.

**2. What does `concat` do with a column that exists in only one table?**
Keeps it and fills the other rows with NaN.

## 3
### Shape: long and wide

The caption: *"Most analysis and plotting prefers long form."* The picture's last box: `joined`.

### Same facts, two layouts

Data about sales per item per month can be written two ways. A **wide** table is like a school report card or a cricket scoreboard, one row per item and one column per month:

```
item   Jan  Feb
chai     2    4
vada     3    0
```

A **long** table has one row per **observation** (one measurement), with the month as a value in a column:

```
item  month  qty
chai  Jan      2
chai  Feb      4
vada  Jan      3
vada  Feb      0
```

Both hold exactly the same eight facts. Wide is easy for a human to scan (and is what you'd put in a spreadsheet report). **Long** ("tidy") data is what most tools want: each **variable** is a column (item, month, qty), each **observation** is a row. Groupby, filtering by month, and plotting one line per item are one-liners on long data and awkward on wide data. Imagine trying to filter "February only" when each month is its own column, or adding a March column every month.

| | Wide | Long (tidy) |
|---|---|---|
| Rows | One per item | One per item per month |
| Months live in | Column **names** | A column of **values** |
| New month means | A new column (schema change) | New rows (no schema change) |
| Good for | Reading, reports, matrices | Groupby, filtering, plotting, databases, ML |

### Long → wide: `pivot`

```python
long = pd.DataFrame({
    "item":  ["chai", "chai", "vada", "vada"],
    "month": ["Jan", "Feb", "Jan", "Feb"],
    "qty":   [2, 4, 3, 0],
})
wide = long.pivot(index="item", columns="month", values="qty")
print(wide)
# month  Feb  Jan
# item
# chai     4    2
# vada     0    3
```

`index` becomes the rows, `columns` supplies the new column headers, and `values` fills the cells. Notice the months came out alphabetically (Feb, Jan): as with groupby, text labels sort alphabetically; convert to an ordered category or real dates to control the order, or reindex the columns: `wide[["Jan", "Feb"]]`.

`pivot` requires that each (index, column) pair appear **once**. With duplicates, it can't decide which value to put in a cell and raises an error:

```python
dup = pd.DataFrame({"item": ["chai", "chai"], "month": ["Jan", "Jan"], "qty": [1, 2]})
dup.pivot(index="item", columns="month", values="qty")
# ValueError: Index contains duplicate entries, cannot reshape
```

`pivot_table` handles duplicates by **aggregating** them (the groupby lesson used it):

```python
print(dup.pivot_table(index="item", columns="month", values="qty", aggfunc="sum"))
# month  Jan
# item
# chai     3
```

Use `pivot` when each combination is unique (and you want an error if it isn't, which is useful validation), and `pivot_table` when you want duplicates summed or averaged.

### Wide → long: `melt`

```python
wide2 = pd.DataFrame({"item": ["chai", "vada"], "Jan": [2, 3], "Feb": [4, 0]})
tidy = wide2.melt(id_vars="item", var_name="month", value_name="qty")
print(tidy)
#    item month  qty
# 0  chai   Jan    2
# 1  vada   Jan    3
# 2  chai   Feb    4
# 3  vada   Feb    0
```

`melt` keeps the `id_vars` columns as identifiers and **melts every other column** into two: one holding the old column names (`var_name`) and one holding the values (`value_name`). It is the standard fix for spreadsheets exported with a column per month, per year or per category. A table with 2 items and 2 months gave 4 rows, always `items × melted columns`.

You can also reshape through the index with `stack` (columns → rows) and `unstack` (rows → columns); `wide.stack().reset_index(name="qty")` is another route back to long. `melt` and `pivot` are the clearer, explicit pair.

### Why tidy data pays off: the same question both ways

*"Total quantity per month"* on **long** data:

```python
long.groupby("month")["qty"].sum()      # one line: Feb 4 (4 + 0), Jan 5 (2 + 3)
```

On **wide** data you'd write `wide.sum()` (works here) but "average per item across all months with a filter on two of them" becomes a column-picking puzzle. Plotting libraries want long data: one call per series (`hue="item"` in seaborn), with the grouping variable in a column.

Sanity check: reshaping must **preserve the facts**. After `melt` the sum of `qty` must equal the sum of all numeric cells in the wide table:

```python
assert tidy["qty"].sum() == wide2[["Jan", "Feb"]].to_numpy().sum()      # 9 == 9
```

### Putting the lesson together: a join then a reshape

Real workflows combine all three tools. Starting from the `orders` and `customers` tables:

```python
enriched = orders.merge(customers, on="customer_id", how="left", validate="many_to_one")

by_city = enriched.groupby("city", dropna=False)["amount"].sum()
print(by_city.to_dict())          # {'Delhi': 300, 'Pune': 370, nan: 80}
```

Check by hand: Pune holds orders 1 and 3 (Asha: 250 + 120 = 370); Delhi holds order 2 (300); the orphan order 4 (customer 99, unknown city) is its own `NaN` group with 80, so the three add up to 750, the original total ✓. Because of `dropna=False`, the orphan stays visible instead of vanishing; a plain `groupby("city")` would report only 670 and the missing 80 would go unnoticed.

Then reshape for a report:

```python
report = enriched.pivot_table(index="city", columns="name", values="amount", aggfunc="sum", fill_value=0)
```

and the reverse to hand a plotting library tidy data. The picture's last box, `joined`, is the merged table: one row per order, now carrying customer details, from which every later question is a groupby away.

### Questions to ask before any join or reshape

1. **What is the grain** (one row per what?) of each table, and of the result?
2. **Is the key unique** where it should be? Does it have the same type and formatting on both sides (`10` vs `"10"`, trailing spaces, different case)?
3. **What should happen to unmatched rows**: keep, drop, or investigate?
4. **How many rows** should the result have? Check afterwards
5. **Do totals still reconcile?** Sum a numeric column before and after

### The whole answer, in one minute

> "`merge` joins tables on key columns like a SQL join: inner keeps matches only, left keeps every left row with NaN for unmatched right columns, right is the mirror and outer keeps everything. I default to left joins from the main table, audit with `indicator=True`, and pass `validate='many_to_one'` because duplicate keys multiply rows and inflate totals silently, also comparing row counts and normalising key types. `concat` stacks tables with the same columns, after tagging the source and with `ignore_index=True`, collecting pieces in a list and calling it once. For shape, long or tidy data has one row per observation and suits groupby and plotting, while wide data has values spread across columns; `melt` goes wide to long, `pivot` goes long to wide when each cell is unique, and `pivot_table` aggregates duplicates, and after any reshape I reconcile the totals."

### Reading the diagram

Four boxes: `orders`, `merge on key`, `customers` and `joined`. **The two source tables enter the merge, and the fourth box is the one table that results, ready for grouping or reshaping; every check in this lesson, row counts, unique keys, totals, is about making sure that box is trustworthy.** Say why you should compare row counts and sums before and after a merge.

### What an interviewer will push on

*"What is tidy data and how do you get there with pandas?"* "Tidy data has one variable per column and one observation per row, which makes grouping, filtering and plotting simple; `melt` converts wide tables, with values spread over column names, into that long form, and `pivot` or `pivot_table` converts back for reporting."

*"When does `pivot` fail and what do you use instead?"* "When the same index-and-column pair appears more than once, so a cell would have several values, it raises a duplicate-entries error; `pivot_table` with an `aggfunc` such as sum aggregates them, though the error is also a useful uniqueness check."

> **New words**
> - **Wide format:** one column per category, value cells in a grid.
> - **Long (tidy) format:** one row per observation.
> - **`melt`:** wide to long.
> - **`pivot` / `pivot_table`:** long to wide (the latter aggregates).
> - **`stack` / `unstack`:** move between column and row labels.
> - **Grain:** what one row represents.
> - **Reconcile:** check totals match before and after.
> - **`fill_value`:** replaces NaN in a pivoted table.

### Check yourself

**1. A wide table has 3 items and 4 month columns. How many rows after `melt`?**
12 (3 items × 4 months).

**2. Why use `dropna=False` when grouping a merged table by city?**
Orders with unknown cities would otherwise be dropped from the totals.
