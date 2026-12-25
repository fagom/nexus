---
title: The ledger that calculates
level: beginner
minutes: 10
summary: "A shopkeeper's book with columns for item, price and quantity. pandas is that, with a million rows. Before anything else: look at what's really in it."
outcomes:
  - Load tables and create them
  - Get an overview in a minute
  - Calculate new columns
  - Say when pandas is the wrong tool
key_points:
  - A DataFrame is several columns with a common row label.
  - Always look first. head, info, describe, value_counts.
  - Calculate with columns, not with rows.
  - "If a number column has the type str, something's in it that isn't a number."
references:
  - {kind: docs, title: "10 minutes to pandas", url: "https://pandas.pydata.org/docs/user_guide/10min.html", source: pandas, minutes: 20, why: "Everything once, briefly. Good as a first round."}
  - {kind: docs, title: "Getting started tutorials", url: "https://pandas.pydata.org/docs/getting_started/intro_tutorials/index.html", source: pandas, minutes: 40, why: "Ten short lessons, each with one question (\"How do I …?\") and pictures."}
  - {kind: course, title: "Python Data Science Handbook", url: "https://jakevdp.github.io/PythonDataScienceHandbook/", source: Jake VanderPlas, minutes: 60, why: "Chapter 3 is about pandas. Written for an older version, but the ideas are the same."}
interview:
  - q: You get an unknown CSV. What are your first five minutes?
    level: beginner
    a: "I look at the raw file first, a few lines, for separator, header and encoding. Then shape, head and a random sample, because the first rows are often untypical. info for types and missing values, describe for impossible minimums and maximums, value_counts for the category columns, that's where spelling variants show up. And I check whether the column that's supposed to be unique really is."
  - q: When don't you use pandas?
    level: intermediate
    a: "If the data's in a database and the database can do the calculation, I do it there and fetch only the result. If it's larger than the memory, I take DuckDB or Polars, or Spark if one machine really isn't enough. For a handful of records, a list of dicts is simpler. And for pure number matrices, NumPy."
---
A shopkeeper has a thick book. Columns at the top: *item, price, quantity*. One line per sale. On the edge a running number so that you can say "look at line 17".

That's a **DataFrame**. One column of it is a **Series**. The running number is the **index**.

```python
import pandas as pd

sales = pd.DataFrame({
    "item":  ["chai", "samosa", "chai", "jalebi"],
    "price": [15, 20, 15, 30],
    "qty":   [2, 1, 3, 4],
})
sales["total"] = sales["price"] * sales["qty"]
sales["total"].sum()          # 215
```

:::slides
title: The parts
frames:
  - title: "Rows and columns"
    text: "On the left the **index**. It's not a column but a label for the row."
    viz:
      - {type: table, rows: ["0", "1", "2", "3"], cols: [item, price, qty], cells: [[chai, 15, 2], [samosa, 20, 1], [chai, 15, 3], [jalebi, 30, 4]]}
  - title: "A column"
    text: "`sales[\"price\"]`: a Series. All of the same type, so quick to calculate with."
    viz:
      - {type: table, rows: ["0", "1", "2", "3"], cols: [item, price, qty], cells: [[chai, 15, 2], [samosa, 20, 1], [chai, 15, 3], [jalebi, 30, 4]], tones: {"0,1": active, "1,1": active, "2,1": active, "3,1": active}}
  - title: "A new column"
    text: "Column times column, **without a loop**. pandas matches the rows by index."
    viz:
      - {type: table, rows: ["0", "1", "2", "3"], cols: [item, price, qty, total], cells: [[chai, 15, 2, 30], [samosa, 20, 1, 20], [chai, 15, 3, 45], [jalebi, 30, 4, 120]], tones: {"0,3": found, "1,3": found, "2,3": found, "3,3": found}}
:::

## First look, then calculate

A doctor feels your pulse before prescribing anything. With every new table, do this:

```python
sales.shape                       # (4, 4)
sales.head()                      # the first five
sales.sample(3, random_state=1)   # and some from the middle
sales.info()                      # types, how many aren't missing
sales.describe()                  # minimum, maximum, mean
sales["item"].value_counts()      # which values, how often
```

:::compare
title: What do you look for?
tabs:
  - label: info()
    text: |
      - Is a price of type `str`? Then there's a "₹" or "n/a" somewhere in it.
      - "Non-Null Count" smaller than the number of rows? Something's missing.
      - An ID as `float64`? Then there are gaps in it, and 17 has become 17.0.
  - label: describe()
    text: |
      - Age 999, price −1: somebody has filled in "unknown" with a number.
      - Mean far from the median (50%)? A few giants.
  - label: value_counts()
    text: |
      - `Mumbai`, `mumbai`, `Mumbai ` (with a space), `Bombay`: four values, one city.
:::

:::quiz
questions:
  - q: "`df[\"price\"].sum()` returns '152030' instead of 65. Why?"
    options: ["A bug", "The column is text. Adding text means putting it one behind the other", "Too few rows", "The index's wrong"]
    answer: 2
    why: "`pd.to_numeric` helps. How exactly is in the lesson on cleaning."
  - q: "What does describe() show for a text column?"
    options: ["Mean", "An error", "The longest one", "Not included by default. With include=\"all\": number, how many different, the most frequent"]
    answer: 4
    why: "By default only the numbers. So a column missing in the output is itself a hint: it isn't a number column."
:::

## Loading

```python
import io
csv_text = "id;date;amount\n007;2026-01-05;1200\n008;2026-01-06;950\n"

orders = pd.read_csv(
    io.StringIO(csv_text),          # usually a file name
    sep=";",
    dtype={"id": "string"},         # otherwise 007 becomes 7
    parse_dates=["date"],
)
```

The two settings save you a lot of trouble. **Numbers that aren't numbers** (postcodes, phone numbers, account numbers) must be loaded as text. A leading zero is otherwise gone for good.

For large data, Parquet is better than CSV: it stores the types, is compressed, and only the columns that you want are read. `df.to_parquet("sales.parquet")`.

## No loops over rows

:::compare
title: Three ways to the total
tabs:
  - label: Columns ✓
    text: |
      ```python
      sales["total"] = sales["price"] * sales["qty"]
      ```
      One compiled run. For a million rows, a few milliseconds.
  - label: apply
    text: |
      ```python
      sales.apply(lambda r: r["price"] * r["qty"], axis=1)
      ```
      Calls a Python function per row. For a million rows, several seconds.
  - label: iterrows ✗
    text: |
      ```python
      for i, r in sales.iterrows(): ...
      ```
      Even slower, because a new Series is built for every row.
:::

With conditions too, there are columns: `np.where(sales["qty"] > 2, "bulk", "single")`. For text: `sales["item"].str.upper()`. For dates: `orders["date"].dt.month`.

:::order
prompt: "A new question about a table. How do you proceed?"
items:
  - "Say in one sentence what one row is"
  - "Look at the data"
  - "Clean what's in the way of the question"
  - "Calculate"
  - "Check the result against something you know"
why: "\"One row = one sale\" or \"one row = one customer\"? If this isn't clear, you count wrongly afterwards. And the last step catches most of the rest: if the total turnover is suddenly double, there are duplicates."
:::

:::sort
prompt: pandas or something else?
buckets: [pandas, Database, Simple Python]
items:
  - {text: "A CSV with 300,000 rows, find out something", into: pandas, why: "Exactly the right size."}
  - {text: "Turnover per month from a table with 2 billion rows", into: Database, why: "Let it add up there, fetch 12 rows."}
  - {text: "Read five settings", into: Simple Python, why: "A dict."}
  - {text: "Prepare training data for a model", into: pandas, why: "scikit-learn takes DataFrames directly."}
:::

:::note
kind: insight
title: Polars and DuckDB
text: "Two newer tools you'll often meet. **Polars** is similar to pandas, uses all the cores, and plans calculations before it runs them. **DuckDB** runs SQL directly on CSV and Parquet files, even if they're larger than the memory. Whoever understands pandas is quickly at home there."
:::

:::video
youtube_id: zmdjNSmRXF4
title: "Python Pandas Tutorial (Part 2): DataFrame and Series Basics - Selecting Rows and Columns"
channel: Corey Schafer
minutes: 33
why: "Explains the DataFrame as a dict of lists. After it, the rest is easier to remember."
:::

:::think
prompt: |
  Your table of sales has 10,000 rows and the total is ₹4,812,000. The accounts department says ₹4,790,000. Name four possible causes, and with which line you'd check each.
answer: |
  1. **Duplicate rows:** `sales.duplicated().sum()`, or by ID: `sales["id"].duplicated().sum()`.
  2. **Cancelled or test orders** included: `sales["status"].value_counts()`.
  3. **A different period:** `sales["date"].min(), sales["date"].max()`. Often the time zone: an order on the 31st at 23:30 IST is still the 31st in UTC, but one at 02:00 on the 1st is the 31st there.
  4. **With or without tax/delivery**, or refunds as a separate row with a positive number: `sales["amount"].describe()`, are there any negative ones?

  Then narrow down: compare sums **per month**, then in the wrong month per day. After two steps, you usually have a handful of rows in front of you.

  Don't look for the mistake by staring at the code. Halve the data until it's small enough to look at.

  And don't automatically assume that the accounts department is right. Sometimes nobody knew about the difference before.
:::
