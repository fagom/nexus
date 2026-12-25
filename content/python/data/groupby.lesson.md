---
title: Sort, count, put together
level: intermediate
minutes: 11
summary: "Mumbai's dabbawalas sort thousands of lunch boxes by station, each group is handled on its own, and then the result comes together. groupby is exactly this, in one line."
outcomes:
  - Use groupby with several key figures
  - Tell agg, transform and filter apart
  - Calculate shares and rankings within groups
  - Avoid the average of averages
key_points:
  - Split, calculate, put together.
  - agg makes one row per group. transform gives every row its group value back.
  - Name the results, then nobody has to guess.
  - Never average averages if the groups differ in size.
  - Rows without a key silently disappear.
references:
  - {kind: docs, title: "Group by: split-apply-combine", url: "https://pandas.pydata.org/docs/user_guide/groupby.html", source: pandas, minutes: 30, why: "The full chapter. Sections on agg, transform and filter are the most important."}
  - {kind: docs, title: "Reshaping and pivot tables", url: "https://pandas.pydata.org/docs/user_guide/reshaping.html", source: pandas, minutes: 20, why: "When the result should look like a cross table."}
  - {kind: course, title: "Python Data Science Handbook", url: "https://jakevdp.github.io/PythonDataScienceHandbook/", source: Jake VanderPlas, minutes: 60, why: "The section \"Aggregation and Grouping\" with the famous split-apply-combine drawing."}
interview:
  - q: What's the difference between agg and transform?
    level: intermediate
    a: "agg shrinks each group to one row, I get as many rows as groups. transform calculates per group too, but returns a value for each original row, in the same order. I need this for shares of the group total, deviations from the group mean, or filling gaps with the group median. Without transform, I'd have to aggregate and merge it back."
  - q: "What's the catch with groupby().apply()?"
    level: intermediate
    a: "It calls a Python function per group, so with many small groups it's slow, whereas sum or mean are compiled. And the shape of the result depends on what the function returns, which easily surprises. I first try whether it can be done with built-in functions and an auxiliary column beforehand. Nearly always it can."
---
Every morning, thousands of lunch boxes in Mumbai. At a station they're **sorted by destination**. A team takes each group and does its thing. In the end, it all comes together again.

Three steps: **split, calculate, put together.**

```python
import pandas as pd

sales = pd.DataFrame({
    "region": ["West", "West", "South", "South", "South"],
    "item":   ["chai", "vada", "dosa", "chai", "dosa"],
    "amount": [300, 200, 100, 50, 350],
})
sales.groupby("region")["amount"].sum()
# region
# South    500
# West     500
```

:::slides
title: What happens
frames:
  - title: "Split"
    text: "By the value in `region`."
    viz:
      - {type: table, rows: ["0", "1", "2", "3", "4"], cols: [region, amount], cells: [[West, 300], [West, 200], [South, 100], [South, 50], [South, 350]], tones: {"0,0": blue, "0,1": blue, "1,0": blue, "1,1": blue, "2,0": amber, "2,1": amber, "3,0": amber, "3,1": amber, "4,0": amber, "4,1": amber}}
  - title: "Calculate"
    text: "The sum for each group by itself."
    viz:
      - {type: map, title: groups, entries: [[West, "300 + 200"], [South, "100 + 50 + 350"]], tones: {West: blue, South: amber}}
  - title: "Put together"
    text: "One row per group. The group name's now the index."
    viz:
      - {type: table, rows: [South, West], cols: [amount], cells: [[500], [500]], tones: {"0,0": amber, "1,0": blue}}
:::

## Several figures, with names

```python
report = sales.groupby("region", as_index=False).agg(
    total=("amount", "sum"),
    orders=("amount", "size"),
    average=("amount", "mean"),
    items=("item", "nunique"),
)
#   region  total  orders     average  items
# 0  South    500       3  166.666667      2
# 1   West    500       2  250.000000      2
```

`name=("column", "function")`. Like that you know in three months' time what the column means. `as_index=False` leaves the region as a normal column.

By several keys: `groupby(["region", "item"])`. And if you'd like a cross table:

```python
sales.pivot_table(index="region", columns="item", values="amount", aggfunc="sum", fill_value=0)
```

## The group value for every row

"What **share** of its region's turnover does each sale have?" You need two things next to each other: the individual amount and the group's sum. `agg` has thrown the individual rows away.

```python
region_total = sales.groupby("region")["amount"].transform("sum")
sales["share"] = sales["amount"] / region_total
sales["share"].round(2).tolist()       # [0.6, 0.4, 0.2, 0.1, 0.7]
```

:::compare
title: How many rows come out?
tabs:
  - label: agg
    text: |
      **One per group.** For reports.
  - label: transform
    text: |
      **As many as before.** Each gets its group's value. For shares, deviations, filling gaps:

      ```python
      df["price"] = df["price"].fillna(df.groupby("item")["price"].transform("median"))
      ```
  - label: filter
    text: |
      **Whole groups stay or go.**

      ```python
      sales.groupby("region").filter(lambda g: len(g) >= 3)
      ```
      Only regions with at least 3 sales.
  - label: rank, cumsum, shift
    text: |
      As many as before too. The best per region:

      ```python
      best_first = sales.sort_values("amount", ascending=False)
      best_first.groupby("region").head(1)
      ```
:::

:::quiz
questions:
  - q: "You want to mark each customer whose order is above **their own** average. What do you take?"
    options: ["agg", "transform(\"mean\") and compare", "filter", "pivot_table"]
    answer: 2
    why: "`df[\"amount\"] > df.groupby(\"customer\")[\"amount\"].transform(\"mean\")`. A mask with as many rows as df."
  - q: "`size` or `count`?"
    options: ["The same", "count is newer", "size counts rows, count only those without a gap in this column", "size counts groups"]
    answer: 3
    why: "If the two differ, there are gaps. A quick test."
:::

## Three things that go wrong

**1. The average of averages.** South has 3 sales with an average of 167, West 2 with 250. Overall average? Not (167 + 250) / 2 = 208, but 1000 / 5 = **200**. If the groups differ in size, always calculate from the sums.

It can even turn round completely:

:::bars
title: Success rate of two treatments (an example)
unit: "%"
caption: "A is better for easy cases and for hard ones. Overall B looks better, because A was given mostly the hard ones. That's called Simpson's paradox."
items:
  - {label: "easy: A (90 of 100)", value: 90}
  - {label: "easy: B (800 of 1000)", value: 80}
  - {label: "hard: A (300 of 1000)", value: 30}
  - {label: "hard: B (20 of 100)", value: 20}
  - {label: "overall: A (390 of 1100)", value: 35.5}
  - {label: "overall: B (820 of 1100)", value: 74.5}
:::

**2. Missing keys disappear.** Rows with an empty `region` aren't in any group. The sum of all groups is then smaller than the overall sum, without any message. `groupby("region", dropna=False)` makes them a group of their own.

**3. Counted twice.** If the table came out of a join, an order with three items may be in it three times. Then `sum("order_total")` is three times too large. So: what's one row?

:::note
kind: tip
title: The check that costs nothing
text: "`report[\"total\"].sum() == sales[\"amount\"].sum()`. If the groups together give the whole, neither has anything disappeared nor been counted twice."
:::

:::sort
prompt: agg, transform or filter?
buckets: [agg, transform, filter]
items:
  - {text: "Turnover per month for the management", into: agg, why: "12 rows."}
  - {text: "Deviation of every sensor value from the mean of its sensor", into: transform, why: "One value per row."}
  - {text: "Only customers with at least five orders, with all their rows", into: filter, why: "Whole groups."}
  - {text: "Number of different products per customer", into: agg, why: "`nunique`"}
:::

:::order
prompt: "The top 3 products per region"
items:
  - "Sum by region and product"
  - "Sort by sum, descending"
  - "The first three of every region: `groupby(\"region\").head(3)`"
why: "First sort, then head per group. head keeps the order within the group."
:::

## If it's slow

Built-in names (`"sum"`, `"mean"`, `"nunique"`) are compiled. `lambda` and `apply` call Python for each group. With 200,000 groups, that's the difference between a tenth of a second and half a minute. Often an extra column **beforehand** helps: instead of `apply(lambda g: (g.price * g.qty).sum())`, first `df["total"] = df.price * df.qty`, then `sum`.

:::video
youtube_id: txMdrV1Ut64
title: "Python Pandas Tutorial (Part 8): Grouping and Aggregating - Analyzing and Exploring Your Data"
channel: Corey Schafer
minutes: 49
why: "Takes its time with what a group object is. On real survey data."
:::

:::think
prompt: |
  Table `orders` with `customer`, `date`, `amount`. For every customer you want: number of orders, total, date of the last order, and the **share of the largest order in their total**. And in a second step, only customers who've ordered in the last 90 days. Write it down.
answer: |
  ```python
  orders = pd.DataFrame({
      "customer": ["a", "a", "b", "b", "c"],
      "date": pd.to_datetime(["2026-01-05", "2026-11-20", "2026-02-01", "2026-03-01", "2026-12-01"]),
      "amount": [100, 300, 50, 50, 80],
  })

  c = orders.groupby("customer", as_index=False).agg(
      n=("amount", "size"),
      total=("amount", "sum"),
      biggest=("amount", "max"),
      last=("date", "max"),
  )
  c["top_share"] = c["biggest"] / c["total"]

  today = pd.Timestamp("2026-12-25")
  active = c[c["last"] >= today - pd.Timedelta(days=90)]
  ```

  - The share can't be calculated directly in `agg` with one built-in function. So fetch both parts and divide afterwards. Quicker than a `lambda`, and readable.
  - `today` as a variable, not `pd.Timestamp.now()` in the middle of it. Then you get the same thing tomorrow for the same data, and can test it.
  - The filter on 90 days comes **after** grouping. If you filtered the orders beforehand, "total" would only be that of the last 90 days. Both can be meant. Ask which one!
:::
