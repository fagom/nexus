## 1
### Split: by one or more keys

Think of the **dabbawalas of Mumbai**. Thousands of tiffin boxes are collected from homes; at a sorting point they are **grouped by destination station**, each group is handled by its own team, and then the results (delivered lunches) are tallied. Three moves: **split** into groups, **apply** something to each group, **combine** the results. That is exactly what `groupby` does, and it is the pandas answer to every "per ___" question: total sales **per region**, average rating **per product**, number of orders **per customer per month**.

The caption: *"`df.groupby(["region", "month"])`"*. The picture shows one box: `rows`.

### The question groupby answers

You have one row per sale and want one row per *group*. Without groupby you'd write a loop with a dictionary of running totals. With it:

```python
import pandas as pd

df = pd.DataFrame({
    "id":     [1, 2, 3, 4, 5, 6, 7, 8],
    "region": ["N", "N", "S", "S", "S", "N", "S", "N"],
    "month":  ["Jan", "Feb", "Jan", "Jan", "Feb", "Jan", "Feb", "Feb"],
    "amount": [100, 150, 200, 50, 120, 80, 60, 170],
})

print(df.groupby("region")["amount"].sum())
# region
# N    500
# S    430
# Name: amount, dtype: int64
```

Check by hand: region N has amounts 100, 150, 80, 170 → 500; region S has 200, 50, 120, 60 → 430. ✓. Eight rows became two.

### What `groupby` actually returns

`df.groupby("region")` doesn't compute anything yet. It returns a **GroupBy object**: a recipe that remembers how rows are partitioned. Work happens when you ask for an aggregate. Conceptually:

```
rows                  split by region                 apply (sum amount)        combine
id region amount      ┌─ N: rows 1,2,6,8 ──┐          N → 500
1  N      100         │                     │   ──▶                       ──▶    region  amount
2  N      150    ──▶  │                     │                                   N       500
3  S      200         └─ S: rows 3,4,5,7 ──┘          S → 430                   S       430
...
```

You can peek at the groups:

```python
g = df.groupby("region")
print(g.ngroups)                        # 2
print(g.size().to_dict())               # {'N': 4, 'S': 4}    rows per group
print(g.get_group("N")["id"].tolist())  # [1, 2, 6, 8]
```

### Several keys: one group per combination

```python
g = df.groupby(["region", "month"])
print(g.size())
# region  month
# N       Feb      2
#         Jan      2
# S       Feb      2
#         Jan      2
# dtype: int64
```

With two keys you get a group for each **combination** that occurs: (N, Feb), (N, Jan), (S, Feb), (S, Jan). The result has a **MultiIndex** (two-level row label). Notice that "Feb" sorts before "Jan": groupby **sorts keys alphabetically by default**, and months written as text are not in calendar order. Fixes: store months as numbers or real dates, use an ordered `category` dtype, or pass `sort=False` to keep the order of first appearance.

To turn the MultiIndex back into ordinary columns (almost always what you want before plotting, saving or merging):

```python
out = df.groupby(["region", "month"])["amount"].sum().reset_index()
print(out)
#   region month  amount
# 0      N   Feb     320
# 1      N   Jan     180
# 2      S   Feb     180
# 3      S   Jan     250
```

or pass `as_index=False`: `df.groupby("region", as_index=False)["amount"].sum()`. Check one: (N, Feb) has ids 2 and 8: 150 + 170 = 320 ✓.

### The three phases, named

| Phase | What happens | Your control |
|---|---|---|
| **Split** | Rows are partitioned by the key values | Choose key columns (or a function, or a computed Series) |
| **Apply** | A function runs on each group | `sum`, `mean`, `count`, `agg`, `transform`, `apply` |
| **Combine** | Results are assembled into one object | Shape depends on whether you reduce, transform or filter |

Keep this table in mind: the **only difference** between `agg`, `transform` and `apply` is the shape of the result of the apply phase.

### What can be a key?

- A column name, or a list of names
- A Series or array aligned to the rows (a computed key): `df.groupby(df["amount"] > 100)` groups into "big" and "small"
- A function applied to the index
- A time period: `df.groupby(pd.Grouper(key="date", freq="M"))` (the time-series lesson)
- A bin: `df.groupby(pd.cut(df["amount"], [0, 100, 200]))`

Rows whose key is missing (`NaN`) are **dropped** from the result by default. Pass `dropna=False` to keep them as their own group, otherwise they silently vanish from your totals:

```python
t = pd.DataFrame({"k": ["a", None, "b"], "v": [1, 2, 3]})
print(t.groupby("k")["v"].sum().to_dict())                 # {'a': 1, 'b': 3}            the 2 vanished!
print(t.groupby("k", dropna=False)["v"].sum().to_dict())   # {'a': 1, 'b': 3, nan: 2}
```

(Total check: always compare the sum of group results to the overall total when it should match: 930 here.)

### Performance in one line

Groupby is implemented in compiled code and handles millions of rows quickly, as long as you use the **built-in aggregations** (`sum`, `mean`, `count`, `min`, `max`, `std`, `nunique`, `first`, `last`). Passing a custom Python function through `apply` falls back to a per-group Python loop, which is much slower; prefer built-ins and `agg` with named aggregations (step 2).

### Reading the diagram

One box: `rows`. **Everything starts as individual rows, one per event, and groupby is the tool that rolls them up; the key you choose decides what one output row will mean, so choose it by asking 'one row per what?'.** Say how many groups `groupby(["region", "month"])` makes in the table above.

### What an interviewer will push on

*"Explain split-apply-combine."* "`groupby` partitions rows by key values, applies a function to each partition and combines the results into one object; reductions like `sum` give one row per group, `transform` returns a value per original row, and `filter` keeps or drops whole groups."

*"What happens to rows with a missing group key?"* "They're dropped by default, which can quietly shrink your totals; I pass `dropna=False` or fill the key first, and I check that group totals reconcile with the overall total."

> **New words**
> - **Split-apply-combine:** partition, process each part, assemble.
> - **GroupBy object:** a deferred recipe for partitions.
> - **Key:** the column(s) defining groups.
> - **MultiIndex:** a row label with several levels.
> - **`reset_index` / `as_index=False`:** turn group keys back into columns.
> - **`size`:** rows per group.
> - **`dropna=False`:** keep missing keys as a group.
> - **Grouper:** groups by time period.

### Check yourself

**1. How many rows does `df.groupby("region")["amount"].sum()` return for our table?**
Two: one each for N and S.

**2. Why might months appear in the order Feb, Jan?**
Keys are sorted alphabetically by default; text months aren't in calendar order.

## 2
### Apply: named aggregation

The caption: *"`.agg(total=("amount", "sum"), orders=("id", "count"))`"*. The picture adds `split by key` and `aggregate`: `rows → split by key → aggregate`.

### Several summaries in one pass

A real report wants more than one number per group: total, number of orders, average, largest. **Named aggregation** says it in one readable statement:

```python
summary = df.groupby("region").agg(
    total=("amount", "sum"),
    orders=("id", "count"),
    avg=("amount", "mean"),
    biggest=("amount", "max"),
)
print(summary)
#         total  orders    avg  biggest
# region
# N         500       4  125.0      170
# S         430       4  107.5      200
```

The pattern is `new_column_name=("source_column", "function")`. Verify one number: region S's mean is 430 ÷ 4 = 107.5 ✓; its biggest amount is 200 ✓. This form is the clearest: the output column names are the ones you choose (no ugly MultiIndex column headers), and the line reads like the report you were asked for.

Older styles you'll meet in code:

```python
df.groupby("region")["amount"].agg(["sum", "mean", "min", "max"])      # list of function names → columns named after them
df.groupby("region").agg({"amount": ["sum", "mean"], "id": "count"})   # dict → MultiIndex column headers (awkward)
df.groupby("region")["amount"].sum()                                    # a single quick aggregate
```

### The aggregation functions

| Function | Meaning | Notes |
|---|---|---|
| `sum`, `mean`, `median`, `min`, `max`, `std`, `var` | The usual statistics | NaN is skipped |
| `count` | Non-missing values in the column | Differs from `size` |
| `size` | Number of rows in the group (including missing) | |
| `nunique` | Distinct values | "How many different customers?" |
| `first`, `last` | First/last non-null value in the group's current order | Order matters |
| `idxmax`, `idxmin` | Index label of the largest/smallest | To find *which row* |
| `quantile(0.9)` | A percentile | |
| `lambda s: ...` / any callable | Custom | Slower; use sparingly |
| `list`, `set` | Collect values | Handy to inspect |

`count` versus `size` is a classic trap:

```python
e = pd.DataFrame({"k": ["a", "a", "b"], "v": [1, None, 3]})
print(e.groupby("k")["v"].count().to_dict())    # {'a': 1, 'b': 1}     non-missing v values
print(e.groupby("k").size().to_dict())          # {'a': 2, 'b': 1}     all rows in each group
print(e.groupby("k")["v"].mean().to_dict())     # {'a': 1.0, 'b': 3.0}  the NaN is ignored
```

When you mean "number of orders", `size()` or `count` of an id column that is never missing; when the column can be missing, they differ.

### Different aggregations for different columns

```python
report = df.groupby(["region", "month"], as_index=False).agg(
    revenue=("amount", "sum"),
    orders=("id", "count"),
    top_order=("amount", "max"),
)
print(report)
#   region month  revenue  orders  top_order
# 0      N   Feb      320       2        170
# 1      N   Jan      180       2        100
# 2      S   Feb      180       2        120
# 3      S   Jan      250       2        200
```

Check (S, Jan): ids 3 and 4 with amounts 200 and 50 → revenue 250, 2 orders, top 200 ✓.

### Sorting and ranking the result

```python
print(df.groupby("region")["amount"].sum().sort_values(ascending=False))
# region
# N    500
# S    430
# Name: amount, dtype: int64
```

For "top 3 products by revenue" add `.nlargest(3)` or `.sort_values(...).head(3)`. For the **top row inside each group** (the biggest sale per region), two idioms:

```python
# 1. sort, then take the first row of each group
print(df.sort_values("amount", ascending=False).groupby("region").head(1)[["region", "id", "amount"]])
#   region  id  amount
# 2      S   3     200
# 7      N   8     170

# 2. idxmax gives the index label of each group's maximum row; use it with loc
print(df.loc[df.groupby("region")["amount"].idxmax(), ["region", "id", "amount"]])
#   region  id  amount
# 7      N   8     170
# 2      S   3     200
```

(The two print the same rows in different order.) `groupby(...).head(n)` returns up to `n` rows from each group, in the table's current order, which is why sorting first matters.

### Filtering whole groups

`filter` keeps or drops **entire groups** by a test on the group:

```python
big = df.groupby("region").filter(lambda g: g["amount"].sum() > 450)
print(big["region"].unique().tolist())          # ['N']      only N's total (500) exceeds 450; S has 430
```

Use it for "customers with at least 3 orders" or "products with enough reviews to trust the average": `df.groupby("customer").filter(lambda g: len(g) >= 3)`. (A faster equivalent for count rules is a `transform("size")` mask, next step.)

### Pivot tables and crosstabs: groupby with the keys spread out

When two keys are involved, a grid is easier to read than a long list. `pivot_table` is groupby plus unstack:

```python
pt = df.pivot_table(index="region", columns="month", values="amount", aggfunc="sum", margins=True)
print(pt)
# month   Feb  Jan  All
# region
# N       320  180  500
# S       180  250  430
# All     500  430  930
```

Rows are regions, columns are months, each cell is the summed amount, and `margins=True` adds the totals row and column. The grand total 930 equals the sum of every `amount`: a check that nothing was dropped. `pd.crosstab(df.region, df.month)` counts occurrences instead (here 2 in every cell). The merging lesson returns to pivot and melt for reshaping.

### `apply`: the escape hatch

```python
spread = df.groupby("region")["amount"].apply(lambda s: s.max() - s.min())
print(spread.to_dict())      # {'N': 90, 'S': 150}
```

N: 170 − 80 = 90; S: 200 − 50 = 150 ✓. Fine for one-off custom statistics; but a Python function per group is slow on thousands of groups. Look for a built-in or a vectorised formulation first (here `agg(lo=("amount","min"), hi=("amount","max"))` then subtract).

### Common mistakes

| Mistake | Effect | Fix |
|---|---|---|
| Grouping on a column with near-unique values (an id) | One group per row; pointless | Choose a coarser key |
| Aggregating a text column with `mean` | Error or dropped column | Select numeric columns explicitly |
| Averaging averages | Wrong: ignores group sizes | Sum the numerators and denominators, then divide |
| Forgetting `reset_index` | MultiIndex surprises downstream | `reset_index()` or `as_index=False` |
| Not checking totals | Silent row loss from NaN keys or filters | Reconcile group sums with the overall sum |
| Using `count` when you meant `size` | Undercounts when there are NaNs | Know the difference |

The "average of averages" error deserves a number: if region A has 1 order of ₹100 and region B has 99 orders of ₹10, the average of the two regional averages is (100 + 10) ÷ 2 = 55, while the true average order is (100 + 990) ÷ 100 = 10.9. Always aggregate from the raw rows.

### Reading the diagram

Three boxes: `rows`, `split by key` and `aggregate`. **The middle box is the partition by key and the last is one aggregate per partition; the width of the arrow into 'aggregate' is the choice of functions, which named aggregation lets you state in one statement.** Say what `.agg(orders=("id", "count"))` produces and what name its column gets.

### What an interviewer will push on

*"How do you compute several different statistics per group?"* "Named aggregation: `groupby(key).agg(total=('amount','sum'), orders=('id','count'), avg=('amount','mean'))`, which gives clearly named flat columns; I use built-in functions for speed and `apply` only when nothing else expresses it."

*"What is the difference between `count` and `size`?"* "`size` counts all rows in each group, while `count` counts non-missing values in a particular column, so they differ whenever that column has NaNs; I use `size` for 'number of rows' and check which I mean."

> **New words**
> - **Aggregation:** reducing a group to one value.
> - **Named aggregation:** `name=("column", "function")`.
> - **`count` vs `size`:** non-missing values vs all rows.
> - **`idxmax`:** label of the group's largest value.
> - **`head(n)` per group:** first n rows of each group.
> - **`filter`:** keeps or drops entire groups.
> - **Pivot table:** a grid of aggregates by two keys.
> - **Margins:** totals added to a pivot table.

### Check yourself

**1. What does `.agg(total=("amount", "sum"))` name its output column?**
`total`.

**2. If region A has one ₹100 order and B has 99 ₹10 orders, what is the correct overall average?**
(100 + 990) ÷ 100 = ₹10.90, not the average of the two regional averages (₹55).

## 3
### Attach: transform

The caption: *"`df.amount / df.groupby("region").amount.transform("sum")`"*. The picture's last box: `summary`.

### When you want the group's answer on every row

`agg` collapses each group to one row. Sometimes you want the **group's statistic attached to every original row**, so you can compare a row with its group: "what share of its region's revenue is this order?", "is this sale above its region's average?", "rank within region". That is **`transform`**: it computes per group but **returns a result the same length as the original table**, aligned to the original index.

```python
df["region_total"] = df.groupby("region")["amount"].transform("sum")
print(df[["id", "region", "amount", "region_total"]].head(4))
#    id region  amount  region_total
# 0   1      N     100           500
# 1   2      N     150           500
# 2   3      S     200           430
# 3   4      S      50           430
```

Every N row carries 500, every S row carries 430. Now arithmetic across row and group is a one-liner:

```python
df["share"] = (df["amount"] / df.groupby("region")["amount"].transform("sum")).round(3)
print(df[["id", "region", "amount", "share"]])
#    id region  amount  share
# 0   1      N     100  0.200
# 1   2      N     150  0.300
# 2   3      S     200  0.465
# 3   4      S      50  0.116
# 4   5      S     120  0.279
# 5   6      N      80  0.160
# 6   7      S      60  0.140
# 7   8      N     170  0.340
```

Verify: row 3 is 200 ÷ 430 = 0.4651 → 0.465 ✓; the N shares 0.2 + 0.3 + 0.16 + 0.34 = 1.0 ✓ (and the S shares add to 1.0 too, within rounding: 0.465 + 0.116 + 0.279 + 0.14 = 1.0). **A share-of-group column that sums to 1 within each group is a built-in sanity check.**

### Why not `agg` and a merge?

You *could* compute `agg`, then `merge` back on the key. `transform` does that join for you, keeps the original row order and index, and is shorter and less error-prone. The comparison:

| | `agg` | `transform` | `apply` |
|---|---|---|---|
| Output length | One row per group | One row per **original row** | Anything (depends on the function) |
| Typical use | A summary table | Add a group statistic as a new column | Custom per-group logic |
| Index of result | Group keys | The original index | Varies |

### Common `transform` patterns

```python
g = df.groupby("region")["amount"]

df["vs_region_mean"] = df["amount"] - g.transform("mean")        # deviation from the group's average
df["is_above_avg"] = df["amount"] > g.transform("mean")           # boolean flag
df["z"] = (df["amount"] - g.transform("mean")) / g.transform("std")     # standardise within group
df["rank_in_region"] = g.rank(ascending=False, method="first").astype(int)
df["running_total"] = g.cumsum()                                  # running total inside each region
df["orders_in_region"] = df.groupby("region")["id"].transform("size")
df["amount_filled"] = g.transform(lambda s: s.fillna(s.median())) # fill gaps with the GROUP median
```

Details worth checking on our data:

- `rank_in_region` with `ascending=False` ranks the largest as 1. N's amounts (100, 150, 80, 170) rank (3, 2, 4, 1); S's (200, 50, 120, 60) rank (1, 4, 2, 3), so the whole column in row order is `[3, 2, 1, 4, 2, 4, 3, 1]` ✓
- `cumsum` within groups gives, in row order, `[100, 250, 200, 250, 370, 330, 430, 500]`. For region N the running totals are 100, 250 (rows 1, 2), then 330 (row 6) and 500 (row 8); each group's final value equals its total (500, 430) ✓

`method="first"` breaks ties by order of appearance so ranks are unique; other options (`"min"`, `"dense"`, `"average"`) handle ties differently.

### Filtering rows by group properties

Because `transform` returns a row-aligned Series, you can use it as a mask:

```python
has_enough = df.groupby("region")["id"].transform("size") >= 4
df_ok = df[has_enough]                     # keep only regions with at least 4 orders
top_in_region = df["amount"] == df.groupby("region")["amount"].transform("max")
print(df.loc[top_in_region, ["region", "id", "amount"]])   # the largest order in each region
```

This is a fast alternative to `groupby.filter` and `groupby.apply` that stays vectorised.

### Window-style ideas: per-group time features

Combined with sorting, `transform` and `groupby` give "previous value within the same customer", the basis of many ML features:

```python
df = df.sort_values(["region", "id"])
df["prev_amount"] = df.groupby("region")["amount"].shift(1)     # the previous row within the same region
df["change"] = df["amount"] - df["prev_amount"]
```

`shift` never leaks across groups: the first row of each region gets NaN, not the last row of the previous region. (The time-series lesson uses `shift` and `rolling` with exactly this care about the past.)

### Putting it together: a regional report

```python
report = (
    df.groupby("region")
      .agg(total=("amount", "sum"), orders=("id", "count"), avg=("amount", "mean"))
      .assign(share_of_company=lambda t: (t["total"] / t["total"].sum()).round(3))
      .sort_values("total", ascending=False)
)
print(report)
#         total  orders    avg  share_of_company
# region
# N         500       4  125.0             0.538
# S         430       4  107.5             0.462
```

500 ÷ 930 = 0.5376 → 0.538 and 430 ÷ 930 = 0.4624 → 0.462; they sum to 1.0. This is the `summary` box: one tidy table, built from a chain where each step does one thing (aggregate, derive, sort). Pair it with a chart (the visualisation lesson) and you have a report.

### Reasoning about group-based analysis: checklist

1. **"One row per what?"** Decide the output grain before writing code
2. **Pick the right apply**: reduce (`agg`), attach (`transform`), filter (`filter`/mask), or custom (`apply`)
3. **Mind missing keys** (`dropna=False`) and **mixed types** in keys
4. **Reconcile totals**: group sums equal the whole; shares sum to 1
5. **Sort deliberately** before `first`/`last`/`head`/`shift`/`cumsum`: all depend on row order
6. **Keep it vectorised**: built-in aggregates, `transform("sum")` strings rather than lambdas
7. **Watch cardinality**: grouping by a near-unique column is slow and meaningless

### SQL parallels (a good interview bridge)

| pandas | SQL |
|---|---|
| `df.groupby("region")["amount"].sum()` | `SELECT region, SUM(amount) FROM t GROUP BY region` |
| `.agg(total=("amount","sum"), orders=("id","count"))` | `SELECT region, SUM(amount) AS total, COUNT(id) AS orders ...` |
| `.filter(lambda g: g.amount.sum() > 450)` | `... GROUP BY region HAVING SUM(amount) > 450` |
| `transform("sum")` | `SUM(amount) OVER (PARTITION BY region)` (a window function) |
| `groupby.rank()` | `RANK() OVER (PARTITION BY region ORDER BY amount DESC)` |
| `pivot_table` | `SUM(CASE WHEN month = 'Jan' THEN amount END)` columns, or `PIVOT` |

Seeing that `transform` is a **window function** is the key insight that links pandas to SQL.

### The whole answer, in one minute

> "`groupby` is split-apply-combine: it partitions rows by one or more keys, applies a function to each group and combines the results, and the shape of that function decides the result. `agg`, ideally with named aggregation like `total=('amount','sum')`, reduces each group to one row; `transform` returns a value per original row, aligned to the original index, so `df.amount / df.groupby('region').amount.transform('sum')` gives each order's share of its region, and ranks, running totals, z-scores and group-median fills work the same way; `filter` or a transform-based mask keeps whole groups; and `pivot_table` spreads two keys into a grid. I use built-in aggregations for speed, reset the index before further use, remember that missing keys are dropped unless `dropna=False`, that `count` ignores NaN while `size` doesn't, never average averages, sort before order-dependent operations like `head` or `shift`, and reconcile the group totals with the overall total."

### Reading the diagram

Four boxes: `rows`, `split by key`, `aggregate` and `summary`. **The aggregate collapses each group into a number, and the final box is the tidy table you hand to a reader; `transform` is the variant where that group number is broadcast back onto every original row first, which is how you compute shares and deviations.** Say what `transform("sum")` returns for a group of four rows and how it differs from `agg("sum")`.

### What an interviewer will push on

*"What is `transform` and when would you use it instead of `agg`?"* "`transform` runs a group computation but returns a result with the same length and index as the original rows, so I can add it as a column, for example each order's share of its region's total or its rank within the region, while `agg` returns one row per group for a summary table."

*"How is `groupby.transform` related to SQL?"* "It is a window function: `transform('sum')` is `SUM(...) OVER (PARTITION BY key)`, computing an aggregate over a partition while keeping every row; `agg` corresponds to `GROUP BY`, and `filter` to `HAVING`."

> **New words**
> - **`transform`:** a group result broadcast back to every row.
> - **Window function:** an aggregate computed per partition, keeping all rows.
> - **Share (of group):** a row's value divided by its group's total.
> - **`rank`:** position within a group.
> - **`cumsum`:** running total.
> - **`shift`:** the previous (or next) value in order.
> - **Grain:** what one row of the output represents.
> - **`HAVING`:** SQL's filter on aggregated groups.

### Check yourself

**1. Order 3 is ₹200 and region S totals ₹430; what share is that, to three decimals?**
200 ÷ 430 = 0.465.

**2. Which is the pandas counterpart of SQL's `HAVING`?**
`groupby(...).filter(...)` (or a transform-based mask).
