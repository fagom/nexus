## 1
### Load: from dicts and files

Think of a **shopkeeper's ledger book**: columns for *item*, *price* and *quantity*, one line per sale, and a serial number down the margin so you can find "line 17". An Excel sheet is the same idea with a nicer grid. A pandas **DataFrame** is that ledger inside Python: a **table with named columns and labelled rows**, where each column holds values of one type, and where you can sort, filter, total, group and join the whole thing with a line of code instead of dragging formulas around.

The caption: *"`pd.DataFrame(data)` or `pd.read_csv(path)`."* The picture shows one box: `csv`.

### Where pandas fits

**pandas** (the name comes from "panel data") is the standard Python library for tabular data. It sits on top of NumPy (each column is a NumPy array, or a close relative) and adds three things NumPy lacks: **labels** (column names and row indexes), **mixed column types** in one table, and **handling for messy real-world data** (missing values, dates, text). You will use it for cleaning data, analysing logs and metrics, preparing features for machine learning, and reading evaluation results in the observability module.

```python
import pandas as pd        # conventional alias
```

(Install with `pip install pandas` or `uv add pandas`.)

### The two structures

| Structure | What it is | Analogy |
|---|---|---|
| **Series** | A **single labelled column**: values plus an index | One column of the ledger |
| **DataFrame** | A table: **several Series sharing the same index** | The whole ledger |

```python
s = pd.Series([10, 20, 30], index=["a", "b", "c"])
print(s)
# a    10
# b    20
# c    30
# dtype: int64
print(s["b"], s.iloc[0])       # 20 10      by label, by position
print(s * 2)                   # a 20, b 40, c 60   (vectorised, like NumPy)
```

A Series is NumPy plus labels. The **index** is the set of row labels: by default 0, 1, 2, ... (a `RangeIndex`), but it can be anything: dates, order ids, names.

### Building a DataFrame from Python data

The most common shape is a **dict of columns** (each key a column name, each value a list of that column):

```python
data = {
    "item":  ["chai", "samosa", "jalebi", "chai"],
    "price": [15, 20, 30, 15],
    "qty":   [2, 3, 1, 4],
}
df = pd.DataFrame(data)
print(df)
#      item  price  qty
# 0    chai     15    2
# 1  samosa     20    3
# 2  jalebi     30    1
# 3    chai     15    4
```

The left-hand column (0..3) is the **index**. The other common source is a **list of records** (one dict per row), which is what you get from JSON APIs:

```python
rows = [{"item": "chai", "price": 15}, {"item": "samosa", "price": 20}]
pd.DataFrame(rows)          # same result, row by row
```

Missing keys in a record become `NaN` automatically.

### Loading from files

```python
df = pd.read_csv("sales.csv")                       # the most common
df = pd.read_csv("sales.csv", usecols=["item", "price"], dtype={"item": "string"})
df = pd.read_csv("sales.csv", parse_dates=["date"]) # turn a text column into real dates
df = pd.read_json("orders.json")
df = pd.read_excel("report.xlsx", sheet_name="Q3")  # needs openpyxl
df = pd.read_parquet("events.parquet")              # columnar binary format: fast and typed
df = pd.read_sql("SELECT * FROM orders", connection)
```

Useful `read_csv` options: `sep=";"` (other delimiter), `header=None`, `names=[...]`, `index_col="id"` (use a column as the index), `na_values=["-", "N/A"]` (extra spellings of "missing"), `nrows=1000` (just peek), `chunksize=100_000` (stream a huge file in pieces), `encoding="utf-8"`. To test code without a file, wrap text in `io.StringIO`:

```python
import io
csv = "item,price,qty\nchai,15,2\nsamosa,20,3\njalebi,,1\n"
d2 = pd.read_csv(io.StringIO(csv))
print(d2)
#      item  price  qty
# 0    chai   15.0    2
# 1  samosa   20.0    3
# 2  jalebi    NaN    1
print(d2.dtypes)
# item      str       (older pandas shows "object")
# price    float64    (the blank forced the whole column from int to float)
# qty        int64
```

Notice that the blank price became `NaN` (a missing value) **and** turned the column into floats, because plain integer columns cannot hold NaN. That small fact explains many "why did my ints become floats?" surprises. (Pandas has nullable integer types, `Int64` with a capital I, which can hold missing values; the cleaning lesson uses them.)

### Writing back out

```python
df.to_csv("out.csv", index=False)        # index=False: don't write the 0,1,2 numbering as a column
df.to_parquet("out.parquet")
df.to_json("out.json", orient="records")
df.to_dict(orient="records")             # list of dicts, e.g. to return from an API
```

Forgetting `index=False` is the classic way to get an unexpected extra "Unnamed: 0" column when you read the file back.

### Shape and structure

```python
print(df.shape)               # (4, 3)    rows, columns
print(list(df.columns))       # ['item', 'price', 'qty']
print(df.index)               # RangeIndex(start=0, stop=4, step=1)
len(df)                       # 4 rows
```

Because each column is separate, a DataFrame can hold text, integers, floats, dates and booleans side by side, which a plain 2-D NumPy array cannot (NumPy would promote everything to one type).

### Reading the diagram

One box: `csv`. **Real data nearly always arrives from a file, a database or an API, and the first box stands for that source: `read_csv` is where raw text becomes a typed table.** Say what happens to an integer column when one value in the file is blank.

### What an interviewer will push on

*"What is the difference between a Series and a DataFrame?"* "A Series is one labelled column: values plus an index. A DataFrame is a two-dimensional table of several Series sharing an index, each column with its own dtype."

*"Why did my integer column become float after loading?"* "A blank in the file becomes `NaN`, which is a float concept, and a standard NumPy-backed integer column can't hold it, so pandas promotes the column to float64; the nullable `Int64` dtype avoids that."

> **New words**
> - **pandas:** the standard Python library for tabular data.
> - **DataFrame:** a table of labelled columns and rows.
> - **Series:** a single labelled column.
> - **Index:** the row labels.
> - **`read_csv`:** loads a CSV file into a DataFrame.
> - **`NaN`:** the marker for a missing value.
> - **Parquet:** a fast, typed, columnar file format.
> - **Nullable dtype:** an integer or boolean type that can hold missing values.

### Check yourself

**1. What does `df.shape` return for 4 rows and 3 columns?**
`(4, 3)`.

**2. Why pass `index=False` to `to_csv`?**
To avoid writing the row numbers as an extra column.

## 2
### Inspect: look first

The caption: *"`df.head()`, `df.dtypes`, `df.describe()`."* The picture adds `DataFrame` and `column ops`: `csv → DataFrame → column ops`.

### Never analyse data you haven't looked at

A doctor takes your pulse and temperature before prescribing anything. Before computing a single average, **look at the data**: how big is it, what are the columns, what types did pandas guess, what's missing, what values are typical or suspicious. Five minutes here prevents wrong conclusions built on a bad load (a price column read as text, dates in two formats, a stray `-1` meaning "unknown").

### The inspection toolkit

```python
df = pd.DataFrame({
    "item":  ["chai", "samosa", "jalebi", "chai"],
    "price": [15, 20, 30, 15],
    "qty":   [2, 3, 1, 4],
})
```

| Call | Tells you |
|---|---|
| `df.head(n)` / `df.tail(n)` | The first / last `n` rows (default 5): "does it look right?" |
| `df.shape` | `(rows, columns)` |
| `df.info()` | Columns, non-null counts, dtypes, memory: the best one-glance summary |
| `df.dtypes` | The type of each column |
| `df.describe()` | Count, mean, std, min, quartiles, max for numeric columns |
| `df.describe(include="all")` | Adds counts, unique values and top value for text columns |
| `df.isna().sum()` | Missing values per column |
| `df["item"].value_counts()` | How often each distinct value appears |
| `df["item"].nunique()` | Number of distinct values |
| `df.sample(5, random_state=0)` | A random 5 rows (reproducible) |

```python
print(df.head(2))
#      item  price  qty
# 0    chai     15    2
# 1  samosa     20    3

df.info()
# <class 'pandas.DataFrame'>
# RangeIndex: 4 entries, 0 to 3
# Data columns (total 3 columns):
#  #   Column  Non-Null Count  Dtype
# ---  ------  --------------  -----
#  0   item    4 non-null      str
#  1   price   4 non-null      int64
#  2   qty     4 non-null      int64
# dtypes: int64(2), str(1)
```

(The type name for text depends on your pandas version: newer releases show `str`, older ones `object`. Both mean "text".)

Reading `info()`: if a column you expected to have 4 values says "3 non-null", one is missing. If `price` shows `object`/`str` instead of a number type, something non-numeric (like `"₹15"` or `"N/A"`) is hiding in it.

### `describe()`: a numeric snapshot

```python
print(df.describe())
#            price       qty
# count   4.000000  4.000000
# mean   20.000000  2.500000
# std     7.071068  1.290994
# min    15.000000  1.000000
# 25%    15.000000  1.750000
# 50%    17.500000  2.500000
# 75%    22.500000  3.250000
# max    30.000000  4.000000
```

How to read it: **count** is how many non-missing values (compare to the row count to spot gaps); **mean** versus **50%** (the median) tells you about skew (a mean far above the median means a few huge values); **min/max** reveal impossible numbers (a negative quantity, an age of 400); **std** says how spread out the values are. Here the mean price is 20 but the median is 17.5, because the 30 pulls the mean up.

### Categorical columns: `value_counts`

```python
print(df["item"].value_counts())
# item
# chai      2
# samosa    1
# jalebi    1
# Name: count, dtype: int64
```

For text columns this is the most useful check: typos (`"Chai"`, `"chai "`, `"CHAI"` as separate values), unexpected categories, and one dominant value all show up. Add `normalize=True` for proportions, `dropna=False` to count missing values too.

### Dtypes and why they matter

| dtype | Meaning | Gotcha |
|---|---|---|
| `int64`, `float64` | Numbers | A single bad string turns the column into `object`/`str` |
| `object` / `str` / `string` | Text (or mixed Python objects) | Numbers stored as text sort alphabetically: `"10" < "9"` |
| `bool` | True/False | |
| `datetime64[ns]` | Real dates and times | Needs `pd.to_datetime`: otherwise they're just text |
| `category` | A fixed set of labels | Saves memory for columns like country or status |
| `Int64`, `boolean` (capitalised) | Nullable integer/boolean | Can hold missing values |

Convert with `astype`, `pd.to_numeric` and `pd.to_datetime`:

```python
df["price"] = df["price"].astype("float32")
df["region"] = df["region"].astype("category")       # many repeats of few labels: much smaller in memory
df["date"] = pd.to_datetime(df["date"])
```

Check memory: `df.memory_usage(deep=True).sum()` (bytes). If a big file is slow, `usecols`, `dtype=` and `category` columns are the first fixes.

### The index: a label per row

The index is more than numbering: it supports lookups by label and **automatic alignment** when you combine two tables or Series:

```python
a = pd.Series([1, 2, 3])                              # index 0, 1, 2
b = pd.Series([10, 20, 30], index=[1, 2, 3])
print(a + b)
# 0     NaN       0 exists only in a
# 1    12.0       1 + 10 (matched by LABEL, not position!)
# 2    23.0
# 3     NaN       3 exists only in b
```

Pandas matches rows by **label**, not position. That is powerful (joining on dates) and a classic source of silent `NaN`s when indexes don't line up. If you want position-based behaviour, use `.to_numpy()` or `reset_index(drop=True)`.

Common index operations:

| Call | Does |
|---|---|
| `df.set_index("order_id")` | Make a column the index |
| `df.reset_index()` | Turn the index back into a column (and restore 0..n−1) |
| `df.sort_index()` | Sort by index |
| `df.loc["a"]` / `df.iloc[0]` | Select by label / by position (next lesson) |

### Sorting and ranking

```python
print(df.sort_values("price", ascending=False).head(2))
df.sort_values(["item", "qty"], ascending=[True, False])     # by several columns
df["price"].nlargest(3)                                      # fast top-3
df["price"].rank(method="dense")                             # rank positions
```

### Rename, drop, reorder

```python
df = df.rename(columns={"qty": "quantity"})      # most pandas methods RETURN a new frame
df = df.drop(columns=["quantity"])                # drop columns (or rows with index labels)
df = df[["price", "item"]]                        # reorder / choose columns
```

Almost every pandas method returns a **new** DataFrame rather than modifying in place; assign the result back (`df = df.rename(...)`). Avoid the `inplace=True` flag: it rarely saves memory and doesn't chain.

### Reading the diagram

Three boxes: `csv`, `DataFrame` and `column ops`. **The loaded table sits in the middle; before any column arithmetic you inspect its shape, types, gaps and ranges, because every later operation assumes those are what you think they are.** Say what you would conclude if `df.info()` showed `price` as `object` and `describe()` didn't list it.

### What an interviewer will push on

*"What do you do first when you load a new dataset?"* "Look at it: `head` and `shape`, `info` for dtypes and non-null counts, `describe` for ranges and suspicious values, `isna().sum()` for gaps and `value_counts` on the categorical columns, before computing anything."

*"What does pandas do when you add two Series with different indexes?"* "It aligns on index labels, not positions, producing `NaN` where a label exists in only one; I use `reset_index(drop=True)` or `to_numpy()` when I really want positional arithmetic."

> **New words**
> - **`head` / `tail`:** the first / last rows.
> - **`info()`:** a summary of columns, types and non-null counts.
> - **`describe()`:** summary statistics of numeric columns.
> - **`value_counts()`:** counts of each distinct value.
> - **dtype:** the type of a column.
> - **`category`:** a memory-efficient dtype for repeated labels.
> - **Index alignment:** matching rows by label in operations.
> - **`astype`:** converts a column's type.

### Check yourself

**1. What does a mean far above the median suggest?**
A skewed distribution with a few very large values pulling the mean up.

**2. Why is a numeric column showing dtype `object` suspicious?**
Some non-numeric text is hiding in it, so it wasn't parsed as numbers.

## 3
### Derive: columns as arrays

The caption: *"`df["total"] = df.price * df.qty`."* The picture's last box: `summary`.

### A column is a vector

Each column is a Series, which behaves like a NumPy array with labels. So the whole vectorised thinking from the NumPy lessons applies: arithmetic, comparisons and functions work on **entire columns at once**, with no loop.

```python
df = pd.DataFrame({
    "item":  ["chai", "samosa", "jalebi", "chai"],
    "price": [15, 20, 30, 15],
    "qty":   [2, 3, 1, 4],
})

df["total"] = df["price"] * df["qty"]
print(df)
#      item  price  qty  total
# 0    chai     15    2     30
# 1  samosa     20    3     60
# 2  jalebi     30    1     30
# 3    chai     15    4     60
```

`df["total"] = ...` creates a new column (or overwrites an existing one). Row `i` of the product uses row `i` of each input, because they share the same index. `df.price` and `df["price"]` are the same, but the bracket form is safer: it works with names that have spaces or clash with DataFrame methods (`df.count`, `df.max`), and it is the only form that can *create* a column.

### Derived columns of every kind

```python
df["gst"] = (df["total"] * 0.05).round(2)                 # arithmetic
df["big_order"] = df["total"] >= 50                        # a boolean flag
df["item_upper"] = df["item"].str.upper()                  # text methods via .str
df["label"] = df["item"] + " x" + df["qty"].astype(str)    # combine text and numbers
df["tier"] = pd.cut(df["total"], bins=[0, 30, 60, 1000], labels=["small", "medium", "large"])
df["price_band"] = np.where(df["price"] >= 20, "premium", "regular")   # per-row choice (needs import numpy as np)
```

| Accessor | For | Examples |
|---|---|---|
| `.str` | Text | `.str.lower()`, `.str.strip()`, `.str.contains("chai")`, `.str.split(",")`, `.str.replace(...)` |
| `.dt` | Dates | `.dt.year`, `.dt.month`, `.dt.day_name()`, `.dt.hour` |
| `.cat` | Categories | `.cat.categories` |

Vectorised string and date operations are far faster than a Python loop or `apply`.

### Aggregating a column

A column also reduces to a single number:

```python
print(df["total"].sum())        # 180
print(df["total"].mean())       # 45.0
print(df["total"].max())        # 60
print(df["total"].idxmax())     # 1       the index LABEL of the biggest value
```

And whole-frame summaries: `df[["price", "qty"]].mean()` gives the mean of each listed column; `df.select_dtypes("number").sum()` totals every numeric column.

### `assign`: derive columns in a chain

`df["x"] = ...` modifies the frame. In a pipeline of steps it's neater to **return a new frame** with `assign`, so you can chain without mutating the original:

```python
result = (
    df
    .assign(
        total=lambda d: d["price"] * d["qty"],
        gst=lambda d: (d["total"] * 0.05).round(2),      # can use the column created just above
    )
    .sort_values("total", ascending=False)
    .head(2)
)
print(result)
#      item  price  qty  total  gst
# 1  samosa     20    3     60  3.0
# 3    chai     15    4     60  3.0
```

The `lambda d:` receives the frame as it stands at that step. This **method chaining** style reads top to bottom as a recipe and avoids a trail of half-finished variables.

### `apply` and `map`: when you need Python logic

Vectorised operations first; when the rule is truly custom, use:

```python
df["code"] = df["item"].map({"chai": "C", "samosa": "S", "jalebi": "J"})     # lookup via dict
df["bucket"] = df["total"].apply(lambda t: "high" if t > 50 else "low")      # a function per value
df["summary"] = df.apply(lambda r: f"{r['item']}:{r['qty']}", axis=1)        # a function per ROW (slow)
```

`apply(axis=1)` runs a Python function for each row, which is **orders of magnitude slower** than a vectorised expression (roughly like a plain loop). If you catch yourself writing `axis=1`, ask whether `np.where`, `pd.cut`, `.str` methods, `map` with a dict or plain column arithmetic can do it.

### Missing values flow through

Arithmetic with `NaN` gives `NaN`. Aggregations like `sum` and `mean` **skip** NaN by default (`skipna=True`), unlike plain NumPy:

```python
s = pd.Series([1.0, None, 3.0])
print(s.sum(), s.mean())      # 4.0 2.0      (NaN skipped)
print(s.isna().tolist())      # [False, True, False]
```

The cleaning lesson covers how to decide what to do about them.

### Copies, chained assignment and `SettingWithCopyWarning`

A frequent trap:

```python
subset = df[df["price"] > 15]          # might be a copy or a view: pandas can't say
subset["total"] = 0                    # SettingWithCopyWarning: unclear whether df changes
```

The safe habits: take an explicit `.copy()` when you plan to modify a subset (`subset = df[df.price > 15].copy()`), and change the original in place through `loc` (the selecting lesson). Recent pandas versions use **copy-on-write**, which makes every derived object behave like an independent copy, removing most of this confusion, but writing explicitly is still clearest.

### A worked example: from raw rows to a summary

```python
orders = pd.DataFrame({
    "item":  ["chai", "samosa", "jalebi", "chai", "samosa"],
    "price": [15, 20, 30, 15, 20],
    "qty":   [2, 3, 1, 4, 1],
})
orders["total"] = orders["price"] * orders["qty"]
print(orders["total"].sum())                         # 30 + 60 + 30 + 60 + 20 = 200
print(orders.loc[orders["total"].idxmax(), "item"])  # samosa   (the first row with 60)
print((orders["total"] / orders["total"].sum()).round(2).tolist())   # [0.15, 0.3, 0.15, 0.3, 0.1]
```

Three questions, each answered with one vectorised expression: the grand total (200), which item produced the largest single order (`idxmax` returns the label of the first maximum, and the first order of 60 is the samosa row, 3 × 20), and each order's **share** of revenue (the last list sums to 1.0). The `summary` box in the picture is this: a few numbers distilled from many rows.

### Checking your own work

- `assert df["total"].ge(0).all()`: sanity checks as code (the testing lesson's idea)
- Compare a vectorised result to a small manual calculation on 2–3 rows
- Print `df.head()` after every transformation while developing
- Prefer explicit column lists over "all columns" so a new column can't change results silently

### The whole answer, in one minute

> "A DataFrame is a table of labelled columns, each a Series with its own dtype, sharing an index; I build one from a dict of columns or records, or load it with `read_csv`, `read_parquet` or `read_sql`, remembering that blanks become NaN and turn integer columns into floats and that `index=False` avoids an extra index column on save. Before analysing I inspect it with `head`, `shape`, `info`, `describe`, `isna().sum()` and `value_counts`, and fix dtypes with `astype`, `to_numeric`, `to_datetime` or `category`. Because columns are vectors, I derive new ones with whole-column arithmetic like `df['total'] = df.price * df.qty`, with `.str` and `.dt` accessors, `np.where` and `pd.cut`, avoiding row-wise `apply`, and I chain steps with `assign` for readable pipelines, aware that pandas aligns on index labels and that modifying a subset needs an explicit copy or `loc`."

### Reading the diagram

Four boxes: `csv`, `DataFrame`, `column ops` and `summary`. **The path runs from the file to the table, then through whole-column operations that add new columns, and ends in a few summary numbers; every arrow is a vectorised step, not a loop.** Say why `df["total"] = df.price * df.qty` needs no loop, and what would go wrong if the two columns had different indexes.

### What an interviewer will push on

*"How do you add a column computed from other columns?"* "With whole-column arithmetic, `df['total'] = df['price'] * df['qty']`, which is vectorised and aligned on the index; `assign` does the same in a method chain, and I'd avoid `apply(axis=1)` unless the logic can't be expressed with vectorised tools, since it runs a Python function per row."

*"Why do you get `SettingWithCopyWarning` and how do you avoid it?"* "Modifying a filtered subset may be acting on a copy rather than the original, so the intent is ambiguous; I make explicit copies of subsets I want to change, and update the original through `df.loc[mask, col] = value`."

> **New words**
> - **Derived column:** a column computed from others.
> - **`assign`:** returns a new frame with added columns.
> - **Method chaining:** a pipeline of method calls on one expression.
> - **`.str` / `.dt`:** text and date accessors.
> - **`apply` / `map`:** run a function per value or per row.
> - **`pd.cut`:** bins numbers into labelled ranges.
> - **`idxmax`:** the index label of the maximum.
> - **Copy-on-write:** derived objects behave as independent copies.

### Check yourself

**1. Why is `df.apply(f, axis=1)` often slow?**
It runs a Python function once per row instead of one vectorised operation.

**2. What does `idxmax()` return?**
The index label of the first maximum value.
