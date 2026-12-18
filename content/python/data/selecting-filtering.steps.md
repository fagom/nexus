## 1
### Columns: by name

Think of a **library with two ways of finding a book**. You can ask the librarian by *title and author* ("the Hindi dictionary by Kamil Bulcke") or you can say "the third book on the second shelf". Both reach a book, but the first doesn't break when new books are added and the shelves are shuffled; the second does. A DataFrame has the same two addressing systems: **by label** (column names, index labels) and **by position** (the 0th, 1st, 2nd item). Most of this lesson is learning to pick the right one on purpose, and to filter rows with a condition, which is the thing you'll do in almost every analysis.

The caption: *"`df["a"]` is a Series; `df[["a", "b"]]` is a DataFrame."* The picture shows one box: `DataFrame`.

### Our running table

```python
import pandas as pd

df = pd.DataFrame({
    "item":  ["chai", "samosa", "jalebi", "chai", "vada"],
    "price": [15, 20, 30, 15, 12],
    "qty":   [2, 3, 1, 4, 5],
    "city":  ["Pune", "Pune", "Delhi", "Delhi", "Pune"],
})
#      item  price  qty   city
# 0    chai     15    2   Pune
# 1  samosa     20    3   Pune
# 2  jalebi     30    1  Delhi
# 3    chai     15    4  Delhi
# 4    vada     12    5   Pune
```

### One column: a Series

```python
prices = df["price"]            # a Series: [15, 20, 30, 15, 12] with the index 0..4
print(type(prices).__name__)    # Series
print(df.price.mean())          # attribute style works when the name is a valid identifier
```

A **single** name inside single brackets returns a **Series** (one column, one dimension). Use it when you want to compute something on that column.

### Several columns: a DataFrame

```python
sub = df[["item", "price"]]     # note the DOUBLE brackets
print(type(sub).__name__)       # DataFrame
print(sub.head(2))
#      item  price
# 0    chai     15
# 1  samosa     20
```

The outer brackets are the selection operator; the inner brackets are a **Python list of column names**. A *list* inside gives you a *DataFrame* back, in the order you listed. That order is also how you **reorder** columns. A missing name raises `KeyError`, which is helpful: a typo can't silently produce an empty result.

| Expression | Returns |
|---|---|
| `df["price"]` | Series |
| `df[["price"]]` | DataFrame with one column (still two-dimensional) |
| `df[["item", "price"]]` | DataFrame |
| `df.price` | Series (convenient but fails for names with spaces or that clash with methods such as `count`) |
| `df.filter(items=["item", "qty"])` | DataFrame of the named columns, ignoring missing ones |
| `df.filter(like="i")` | Columns whose names contain "i" (`item`, `price`, `city`) |
| `df.select_dtypes("number")` | Only the numeric columns |
| `df.drop(columns=["qty"])` | Everything except these |

Why does the Series-versus-DataFrame distinction matter? Because the next operation expects one of them: `df["price"].mean()` is one number, while `df[["price", "qty"]].mean()` is a Series of two means. Many libraries, scikit-learn among them, want a **2-D** input (a DataFrame), so passing `df["price"]` where `df[["price"]]` is needed is a frequent error.

### `loc` and `iloc` preview: the two addressing systems

For rows (and rows-and-columns together) pandas offers two accessors that you must not mix up:

| Accessor | Selects by | Slice end | Example |
|---|---|---|---|
| **`.loc[rows, cols]`** | **Labels** (index values, column names) | **Inclusive** | `df.loc[1:2, "item"]` |
| **`.iloc[rows, cols]`** | **Integer positions** | Exclusive (like Python slices) | `df.iloc[1:3, 0:2]` |

```python
print(df.loc[1])                    # the row labelled 1, as a Series
# item     samosa
# price        20
# qty           3
# city       Pune
# Name: 1, dtype: object

print(df.loc[1:2, "item"].tolist())   # ['samosa', 'jalebi']   labels 1 AND 2 (inclusive!)
print(df.iloc[1:3, 0:2])              # positions 1 and 2, columns 0 and 1
#      item  price
# 1  samosa     20
# 2  jalebi     30
```

The inclusive end in `loc` is a deliberate difference: with labels, "from 1 to 2" naturally includes 2. With the default 0..n−1 index the two look almost identical, which hides the difference until the index changes (after a sort, a filter, or `set_index`). The rule: **`loc` = names, `iloc` = counting**. The last row is `df.iloc[-1]`.

### A meaningful index makes `loc` expressive

```python
x = df.set_index("item")
print(x.loc["samosa"].to_dict())     # {'price': 20, 'qty': 3, 'city': 'Pune'}
print(x.loc["chai"])
#       price  qty   city
# item
# chai     15    2   Pune
# chai     15    4  Delhi
```

A label that occurs **more than once** returns several rows (two "chai" lines here), a reminder that an index is a label, not a guaranteed-unique key. If you assume uniqueness, check it: `df.index.is_unique`.

### Selecting rows by position after sorting

```python
print(df.sort_values("price").iloc[:2].item.tolist())     # ['vada', 'chai']    the 2 cheapest rows
print(df.nlargest(2, "price").item.tolist())              # ['jalebi', 'samosa']
```

`nlargest(n, column)` and `nsmallest` are shortcuts for "sort and take the top n", faster on big tables.

### Reading the diagram

One box: `DataFrame`. **Selection always starts from the whole table, and the rest of this lesson narrows it: first by columns (this step), then by rows with masks, then by writing back into chosen cells.** Say which brackets return a Series and which return a DataFrame, and why the difference matters.

### What an interviewer will push on

*"What is the difference between `loc` and `iloc`?"* "`loc` selects by label, with inclusive slice ends, and `iloc` by integer position with exclusive ends like Python slicing; I use `loc` when I mean named rows or columns and `iloc` when I mean 'the first three' or 'the last one'."

*"What does `df['a']` return versus `df[['a']]`?"* "A Series versus a one-column DataFrame; the double-bracket form keeps the table shape that many libraries and later methods expect."

> **New words**
> - **Label:** a name used to address a row or column.
> - **Position:** the integer count of an item (0 is first).
> - **`loc`:** selection by label.
> - **`iloc`:** selection by integer position.
> - **Series / DataFrame:** one column / a table.
> - **`filter`:** selects columns by name patterns.
> - **`select_dtypes`:** selects columns by type.
> - **`nlargest`:** the top n rows by a column.

### Check yourself

**1. Which has an inclusive end, `loc[1:2]` or `iloc[1:2]`?**
`loc[1:2]` includes label 2; `iloc[1:2]` excludes position 2.

**2. How do you select two columns as a DataFrame?**
`df[["a", "b"]]`, with a list inside the brackets.

## 2
### Rows: `loc`, `iloc` and masks

The caption: *"`df.loc[df.price > 10, ["item", "qty"]]`"*. The picture adds `mask`: `DataFrame → mask`.

### The mask: a yes/no column

The way to choose rows by a **condition** is the same trick as NumPy's boolean mask. A comparison on a column returns a Series of True/False, one per row:

```python
mask = df["price"] > 14
print(mask.tolist())        # [True, True, True, True, False]
```

Feed the mask into the table and you keep the rows where it's True:

```python
print(df[mask])
#      item  price  qty   city
# 0    chai     15    2   Pune
# 1  samosa     20    3   Pune
# 2  jalebi     30    1  Delhi
# 3    chai     15    4  Delhi
```

Picture a **sieve**: the mask is the pattern of holes (open where the condition holds), and the table is poured through. In one line: `df[df["price"] > 14]`. The index labels of the surviving rows are kept (0, 1, 2, 3 here, and it would be e.g. 1, 4 if rows 0, 2, 3 were dropped), which is how you can trace back to the original.

### Rows and columns in one go

```python
print(df.loc[df["price"] > 14, ["item", "qty"]])
#      item  qty
# 0    chai    2
# 1  samosa    3
# 2  jalebi    1
# 3    chai    4
```

`loc[row_selector, column_selector]` takes a mask (or labels, or a slice) for rows and a list of names for columns. This single-step form is preferred over chaining `df[mask][cols]` because it is faster, clearer, and (see step 3) it is the form that supports safe assignment.

### Combining conditions: `&`, `|`, `~`

```python
pune_big = df[(df["city"] == "Pune") & (df["qty"] >= 3)]
print(pune_big)
#      item  price  qty  city
# 1  samosa     20    3  Pune
# 4    vada     12    5  Pune
```

Three rules (the same as in NumPy):

1. Use **`&`** for and, **`|`** for or, **`~`** for not, **never** the words `and`, `or`, `not`, which demand a single True/False and raise *"The truth value of a Series is ambiguous"*
2. **Parenthesise each comparison.** `&` binds tighter than `>` or `==`, so `df.price > 15 & df.qty > 1` is parsed as `df.price > (15 & df.qty) > 1` and fails with that same "ambiguous" error
3. Keep each condition on its own line when there are several, naming them:

```python
is_pune = df["city"] == "Pune"
is_bulk = df["qty"] >= 3
print(df[is_pune & is_bulk].shape)       # (2, 4)
print(df[~is_pune].item.tolist())        # ['jalebi', 'chai']    everything NOT in Pune
```

### A toolbox of condition builders

| Need | Expression |
|---|---|
| Equality / inequality | `df.city == "Pune"`, `df.city != "Pune"` |
| One of several | `df.item.isin(["chai", "vada"])` |
| None of several | `~df.item.isin(["chai"])` |
| Range | `df.price.between(15, 20)` (inclusive both ends by default) or `inclusive="left"` |
| Text starts / contains / ends | `df.item.str.startswith("c")`, `.str.contains("am")`, `.str.endswith("a")` |
| Missing / present | `df.price.isna()`, `df.price.notna()` |
| Duplicated | `df.item.duplicated()` (True for the second and later copies) |

```python
print(df[df["item"].isin(["chai", "vada"])].index.tolist())      # [0, 3, 4]
print(df["price"].between(15, 20, inclusive="left").tolist())    # [True, False, False, True, False]
print(df[df["item"].str.startswith("c")].shape[0])               # 2
```

`str.contains` takes a regular expression by default; pass `regex=False` for a plain substring (important with characters like `.` or `(`), and `na=False` so missing text counts as "no match" instead of poisoning the mask with NaN.

### `query`: conditions as readable text

For longer filters, `query` uses a string, and column names appear as plain words:

```python
print(df.query("city == 'Pune' and qty >= 3"))      # same two rows as above
min_price = 12
print(df.query("price > @min_price").shape)         # (4, 4)   @ refers to a Python variable
```

Inside `query`, `and`/`or`/`not` are allowed (it is parsed specially). It reads nicely in method chains; use ordinary masks when the column names have odd characters or the logic needs Python functions.

### Empty results are normal

```python
print(df[df["price"] > 100])
# Empty DataFrame
# Columns: [item, price, qty, city]
# Index: []
print(df.loc[df["price"] > 100, "item"].tolist())   # []
```

A filter with no matches returns an empty table, not an error. Check `len(result)` or `result.empty` before taking `.iloc[0]`, which would raise `IndexError` on an empty frame.

### Position-based selection and counts

```python
print(df.iloc[-1].to_dict())        # {'item': 'vada', 'price': 12, 'qty': 5, 'city': 'Pune'}   the last row
print(df.head(3).shape, df.sample(2, random_state=0).shape)    # (3, 4) (2, 4)
print(df["item"].duplicated().tolist())   # [False, False, False, True, False]
print(df.drop_duplicates("item").index.tolist())   # [0, 1, 2, 4]   keep the first of each item
print(mask.sum(), mask.mean())      # 4 0.8   how many rows match, and what fraction
```

`mask.sum()` and `mask.mean()` are the quickest way to answer "how many?" and "what share?", because True counts as 1.

### Performance and style

- Masks are vectorised, so filtering a million rows takes milliseconds; a Python loop with `if` takes seconds
- Filter **early** (before expensive joins and groupbys) to shrink the data
- Index lookups (`set_index` then `.loc[label]`) are fast for repeated lookups of single keys; masks scan every row
- Name your masks (`is_pune`, `recent`) so the final filter reads like a sentence
- Never build the filtered frame by looping and appending rows; that's quadratic

### Reading the diagram

Two boxes: `DataFrame` and `mask`, joined by an arrow. **The mask is derived from the table by a comparison and then applied back to it; it is a separate yes/no column that decides which rows survive.** Say what happens to the index labels of the rows that pass the filter.

### What an interviewer will push on

*"How do you filter rows on several conditions?"* "Build boolean Series with comparisons, `isin`, `between` or `.str` methods, combine them with `&`, `|` and `~` with each comparison in parentheses, and apply with `df.loc[mask, columns]`; Python's `and` and `or` don't work on Series."

*"Why is `df[(df.price > 15) & (df.qty > 1)]` parenthesised?"* "Because `&` has higher precedence than the comparison operators, so without parentheses Python tries to evaluate `15 & df.qty` first, which raises the ambiguous-truth-value error."

> **New words**
> - **Boolean mask:** a True/False Series used to choose rows.
> - **`&`, `|`, `~`:** element-wise and, or, not.
> - **`isin`:** membership test for each row.
> - **`between`:** range test.
> - **`query`:** filters using a text expression.
> - **Empty DataFrame:** a table with no rows.
> - **`duplicated`:** flags repeat values.
> - **Short-circuit error:** using `and` where `&` is needed.

### Check yourself

**1. What does `mask.mean()` give for a boolean mask?**
The fraction of rows where the condition is True.

**2. Why does `df[df.price > 15 & df.qty > 1]` fail?**
`&` binds tighter than `>`, so the expression is mis-parsed; each comparison needs parentheses.

## 3
### Assign: one step

The caption: *"Write through `loc` so the original changes."* The picture's last box: `subset`.

### Changing values on chosen rows

Selecting is half the job; the other half is **changing** cells: giving every chai a new price, flagging bulk orders, fixing a city name. The safe tool is `loc` with the mask and the column on the **left side** of one assignment:

```python
d = df.copy()
d.loc[d["item"] == "chai", "price"] = 18
print(d["price"].tolist())          # [18, 20, 30, 18, 12]
```

Read it as: "in the rows where item is chai, in the price column, put 18." **One** `loc[rows, column] = value` is a single operation on the real table, so it reliably changes it.

More examples:

```python
d["flag"] = False                                  # add a column, initially False for every row
d.loc[d["qty"] >= 4, "flag"] = True                # switch it on for matching rows
print(d["flag"].tolist())                          # [False, False, False, True, True]

d.loc[d["city"] == "Delhi", "city"] = "New Delhi"  # fix a label
print(d["city"].tolist())                          # ['Pune', 'Pune', 'New Delhi', 'New Delhi', 'Pune']

d.loc[d["price"] > 25, ["price", "qty"]] = [25, 1] # several columns at once
```

The value can also be a column or expression aligned by index: `d.loc[mask, "total"] = d["price"] * d["qty"]`; pandas takes the matching rows from the right-hand side.

### The trap: chained assignment

The tempting version is two steps in a row:

```python
d2 = df.copy()
d2[d2["price"] > 14]["qty"] = 0       # ✗ two separate operations
print(d2["qty"].tolist())              # [2, 3, 1, 4, 5]   nothing changed!
```

What happens: `d2[mask]` creates a **new filtered table** (an independent copy); `["qty"] = 0` then writes into that temporary object, which is thrown away. The original `d2` never changes. Older pandas often emitted a vague `SettingWithCopyWarning` and sometimes *did* modify the original, which made the bug intermittent and confusing. Current pandas uses **copy-on-write**: every derived object behaves as an independent copy, so chained assignment *never* updates the original, and pandas raises a `ChainedAssignmentError` warning telling you so.

```
d2[mask]["qty"] = 0        ✗   two steps: a temporary copy is modified, then discarded
d2.loc[mask, "qty"] = 0    ✓   one step on the real table
```

The rule: **never put two selections before an `=`**. Use one `loc[rows, cols]` on the left.

### Working on a subset deliberately

If you want a modified *independent* subset (leaving the original alone), say so:

```python
bulk = df[df["qty"] >= 3].copy()      # explicit, independent copy
bulk["discount"] = 0.1                # fine: bulk is its own table
```

and if you want the original changed, use `loc`. Both are clear; the confusing middle path (modify a filtered view and hope) is what the warning exists to stop.

### Other safe ways to change values

| Goal | Tool |
|---|---|
| Replace specific values | `df["city"] = df["city"].replace({"Delhi": "New Delhi"})` |
| Choose between two values per row | `df["band"] = np.where(df["price"] >= 20, "premium", "regular")` |
| Several conditions | `np.select([cond1, cond2], [val1, val2], default=...)` |
| Keep where true, replace elsewhere | `df["price"].where(df["price"] > 0, 0)` or `.mask(...)` |
| Cap or floor | `df["qty"].clip(lower=0, upper=100)` |
| Fill gaps | `df["price"].fillna(df["price"].median())` |
| Map codes to labels | `df["city"].map({"Pune": "PNQ", "Delhi": "DEL"})` |

`np.select` is the clean replacement for a stack of `if/elif` over rows:

```python
import numpy as np
conds = [df["qty"] >= 4, df["qty"] >= 2]
labels = ["bulk", "regular"]
df["size"] = np.select(conds, labels, default="single")
print(df["size"].tolist())      # ['regular', 'regular', 'single', 'bulk', 'bulk']
```

Conditions are tried **in order**, and the first match wins, so put the most specific first.

### Setting a single cell, and the index

```python
d.loc[0, "price"] = 17            # row label 0, column price
d.iat[0, 1] = 17                  # position-based single cell (fast)
d.at[0, "price"] = 17             # label-based single cell (fast)
```

When your index is not 0..n−1 (after filtering or sorting), `loc[0, ...]` means *the row labelled 0*, which may not exist; `iloc[0]` means *the first row*. Mixing these up silently edits the wrong row. A defensive habit: `df = df.reset_index(drop=True)` after filtering when you intend to use positions.

### Verifying a change

Because a failed assignment can be silent, **check the result**:

```python
before = df["price"].copy()
df.loc[df["item"] == "chai", "price"] = 18
changed = (before != df["price"]).sum()
print(changed)                    # 2   two rows changed, and our table has exactly two chai rows
assert changed == (df["item"] == "chai").sum()
```

or simply `print(df.loc[df["item"] == "chai", "price"].unique())`. In a pipeline, add an `assert` that counts the affected rows (the testing lesson's habit). The assert holds here because the old chai price (15) differs from the new one (18); if some rows already had the new value, fewer rows would count as changed.

### Putting it together: a small clean-and-flag job

```python
orders = pd.DataFrame({
    "item":  ["chai", "samosa", "jalebi", "chai", "vada"],
    "price": [15, 20, 30, 15, 12],
    "qty":   [2, 3, 1, 4, 5],
    "city":  ["Pune", "Pune", "Delhi", "Delhi", "Pune"],
})

orders["price"] = orders["price"].astype(float)              # make room for decimals first
orders.loc[orders["city"] == "Delhi", "price"] *= 1.1        # a 10% Delhi surcharge on those rows
orders["total"] = (orders["price"] * orders["qty"]).round(2)
orders["bulk"] = orders["qty"] >= 4
print(orders[["item", "city", "total", "bulk"]])
#      item   city  total   bulk
# 0    chai   Pune   30.0  False
# 1  samosa   Pune   60.0  False
# 2  jalebi  Delhi   33.0  False
# 3    chai  Delhi   66.0   True
# 4    vada   Pune   60.0   True
```

Check the arithmetic: jalebi in Delhi is 30 × 1.1 = 33 per unit and 1 unit → 33; Delhi chai is 15 × 1.1 = 16.5 per unit and 4 units → 66. Row 4 (vada, Pune): 12 × 5 = 60. The `astype(float)` line matters. Multiplying integer cells by 1.1 produces decimals such as 16.5, and current pandas refuses to push them into an integer column (`TypeError: Invalid value '[33.  16.5]' for dtype 'int64'`), while older versions silently upcast the column, sometimes with a warning. Converting the column to float first says what you mean and works everywhere.

### A short decision guide

| I want to… | Use |
|---|---|
| See some rows | `df[mask]` or `df.loc[mask, cols]` |
| Change some cells in place | `df.loc[mask, col] = value` |
| Get an independent modified subset | `df[mask].copy()` then modify |
| Change in a pipeline without mutating | `assign`, `np.where`, `where`/`mask` |
| Pick by order | `iloc`, `head`, `nlargest` |

### The whole answer, in one minute

> "Single brackets with a name give a Series and a list of names gives a DataFrame, which also reorders columns. For rows I use `loc` by label, with inclusive slice ends, and `iloc` by integer position, and for conditions I build boolean masks from comparisons, `isin`, `between` and `.str` methods, combine them with `&`, `|` and `~` with each part in parentheses, and apply them in one `df.loc[mask, columns]`, or write them readably with `query`. To change data I assign through a single `df.loc[mask, column] = value`; chaining two selections before the equals sign modifies a temporary copy and leaves the original untouched, so I never do that, I make an explicit `.copy()` when I want an independent subset, and I verify counts after the change."

### Reading the diagram

Three boxes: `DataFrame`, `mask` and `subset`. **The mask picks out the subset of rows, and the last box is what you do with it: look at it, copy it, or write new values through it into the original.** Say why `df[mask]["qty"] = 0` leaves the original unchanged while `df.loc[mask, "qty"] = 0` changes it.

### What an interviewer will push on

*"Why doesn't `df[df.a > 0]['b'] = 1` update the DataFrame?"* "The first selection returns a new object, and the second assignment writes into that temporary; it is chained assignment. With copy-on-write it never updates the original, so I use one `df.loc[df.a > 0, 'b'] = 1`."

*"How do you set a value based on several conditions?"* "`np.select` with a list of conditions and values, evaluated in order with a default, or a chain of `loc` assignments from general to specific; `np.where` for a simple two-way choice."

> **New words**
> - **Chained assignment:** two selections before `=`; changes a temporary.
> - **Copy-on-write:** derived objects are independent copies.
> - **`np.select`:** picks values by the first true condition.
> - **`where` / `mask`:** keep or replace values by condition.
> - **`at` / `iat`:** fast single-cell access by label / position.
> - **`reset_index(drop=True)`:** renumber rows from 0.
> - **Dtype upcast:** a column's type changing to fit new values.
> - **Surcharge:** an extra percentage applied to selected rows.

### Check yourself

**1. How would you set `qty` to 0 for rows where `price > 25`?**
`df.loc[df["price"] > 25, "qty"] = 0`.

**2. In `np.select`, what decides which label a row gets if two conditions are true?**
The first true condition in the list wins.
