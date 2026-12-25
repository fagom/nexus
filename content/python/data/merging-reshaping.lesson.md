---
title: Guest list and meal orders
level: intermediate
minutes: 12
summary: "At a wedding, names and meals have to come together. Two lists, one common number. What happens to guests without an order, and why a table suddenly gets longer than it should."
outcomes:
  - Choose the right kind of join
  - Notice multiplied rows before they distort sums
  - Put tables one below the other
  - Switch between long and wide
key_points:
  - "Usually it's a left join. Keep all of the main table, and look up what fits."
  - Always give validate. It checks what you believe to be true.
  - The number of rows before and after is the most important check.
  - Long for calculating and drawing, wide for reading.
references:
  - {kind: docs, title: "Merge, join, concatenate and compare", url: "https://pandas.pydata.org/docs/user_guide/merging.html", source: pandas, minutes: 25, why: "All variants with before-and-after pictures."}
  - {kind: docs, title: "Reshaping and pivot tables", url: "https://pandas.pydata.org/docs/user_guide/reshaping.html", source: pandas, minutes: 20, why: "melt, pivot, stack, with drawings."}
  - {kind: paper, title: "Tidy Data", url: "https://vita.had.co.nz/papers/tidy-data.pdf", source: Hadley Wickham, minutes: 45, why: "Why the long form makes nearly every tool simpler."}
interview:
  - q: After a merge you have more rows than before. Why?
    level: intermediate
    a: "The key wasn't unique in the right-hand table. If a customer is in there twice, each of their orders appears twice, and sums are too high. I check beforehand with duplicated on the key, and give validate='many_to_one', then pandas raises an error. If the duplicates are legitimate, for instance several addresses, I first have to decide which one I want."
  - q: Inner or left join?
    level: beginner
    a: "Inner keeps only what's in both. That's right if a row without a partner is meaningless. The danger is that data disappears silently. So by default I take a left join from my main table, look at how many had no partner with indicator=True, and decide then. If I need to compare two sources, I use outer."
---
A wedding. The family has the **guest list** (number, name). The caterer has the **orders** (number, meal). On the evening the right plate has to get to the right person.

```python
import pandas as pd

guests = pd.DataFrame({"no": [1, 2, 3], "name": ["Asha", "Ravi", "Meena"]})
meals = pd.DataFrame({"no": [1, 2, 4], "meal": ["veg", "fish", "veg"]})
```

Guest 3 hasn't ordered anything. Meal 4 belongs to no one. What do you do with them? **That's exactly what the kind of join decides.**

:::slides
title: Who's in it?
frames:
  - title: "inner: only those in both"
    text: "`guests.merge(meals, on=\"no\")`. Meena has disappeared, without a message."
    viz:
      - {type: table, rows: ["", " "], cols: ["no", name, meal], cells: [[1, Asha, veg], [2, Ravi, fish]]}
  - title: "left: all guests"
    text: "`how=\"left\"`. Meena stays, her meal is a gap. **The usual choice**: my list, plus what I can look up."
    viz:
      - {type: table, rows: ["", " ", "  "], cols: ["no", name, meal], cells: [[1, Asha, veg], [2, Ravi, fish], [3, Meena, NaN]], tones: {"2,2": bad}}
  - title: "outer: everyone"
    text: "`how=\"outer\"`. Now you see both problems: a guest without a meal, a meal without a guest."
    viz:
      - {type: table, rows: ["", " ", "  ", "   "], cols: ["no", name, meal], cells: [[1, Asha, veg], [2, Ravi, fish], [3, Meena, NaN], [4, NaN, veg]], tones: {"2,2": bad, "3,1": bad}}
:::

With `indicator=True`, you get a column `_merge` that says where each row comes from:

```python
both = guests.merge(meals, on="no", how="outer", indicator=True)
both["_merge"].value_counts()          # both 2, left_only 1, right_only 1
```

## The table that grows

The most dangerous mistake with joins isn't an error message. It's this:

```python
orders = pd.DataFrame({"order": [10, 11], "cust": [1, 1], "amount": [500, 300]})
customers = pd.DataFrame({"cust": [1, 1], "city": ["Pune", "Delhi"]})   # customer 1 twice!

x = orders.merge(customers, on="cust")
len(x), x["amount"].sum()               # (4, 1600)  instead of (2, 800)
```

The customer has moved, and is in the list twice. Each order finds **two** partners and is doubled. The turnover doubles with it.

:::diagram
title: One partner or several?
nodes:
  o1: doc 0,0 Order 10 | 500
  o2: doc 0,2.6 Order 11 | 300
  c1: user 6,0 Cust 1 | Pune
  c2: user 6,2.6 Cust 1 | Delhi
links: ["o1 -> c1", "o1 -> c2", "o2 -> c1", "o2 -> c2"]
hot: [c1, c2]
caption: "2 × 2 = 4 rows. With 1,000 orders and 5 entries, it'd be 5,000."
:::

Tell pandas what you **believe**, then it checks it:

```python
orders.merge(customers, on="cust", validate="many_to_one")
# MergeError: Merge keys are not unique in right dataset; not a many-to-one merge
```

:::note
kind: tip
title: Two lines after every merge
text: "`assert len(x) == len(orders)` for a left join with a look-up table. And `x[\"city\"].isna().mean()`: how many haven't found a partner? If it's suddenly 100%, the key usually has a different type, `\"17\"` on one side and `17` on the other."
:::

:::quiz
questions:
  - q: "Left join of 1,000 orders with a customer table (each customer once). How many rows?"
    options: ["At most 1,000", "At least as many as customers", "Depends", "Exactly 1,000"]
    answer: 4
    why: "Each order has at most one partner, and those without one stay too. That's the rule you can check with assert."
  - q: "Customers who have **never** ordered?"
    options: ["left join from customers, then those without a partner (indicator == 'left_only')", "inner join", "right join", "concat"]
    answer: 1
    why: "Or without a join: `customers[~customers[\"cust\"].isin(orders[\"cust\"])]`. Shorter."
:::

## One below the other

A join puts things **side by side** (new columns). `concat` puts them **one below the other** (new rows):

```python
jan = pd.DataFrame({"item": ["chai"], "qty": [5]})
feb = pd.DataFrame({"item": ["chai"], "qty": [7]})
pd.concat([jan, feb], ignore_index=True)
```

If the columns don't have exactly the same names (`qty` and `Qty`), two columns with many gaps come about. A look at `.columns` afterwards helps. And first collect all in a list, then **one** `concat`. Appending in a loop copies everything every time.

## Long and wide

The same marks, two shapes:

:::compare
title: One set of facts, two tables
tabs:
  - label: Wide
    text: |
      | name | maths | hindi |
      |---|---|---|
      | Asha | 90 | 75 |
      | Ravi | 60 | 88 |

      Good to **read**. Like a school report.
  - label: Long
    text: |
      | name | subject | mark |
      |---|---|---|
      | Asha | maths | 90 |
      | Asha | hindi | 75 |
      | Ravi | maths | 60 |
      | Ravi | hindi | 88 |

      Good to **calculate**. One row = one fact. A new subject means new rows, not a new column.
  - label: Back and forth
    text: |
      ```python
      wide = pd.DataFrame({"name": ["Asha", "Ravi"], "maths": [90, 60], "hindi": [75, 88]})
      long = wide.melt(id_vars="name", var_name="subject", value_name="mark")
      long.pivot(index="name", columns="subject", values="mark")
      ```
      `melt` pours the columns into rows. `pivot` puts them up again.
:::

If `pivot` complains ("Index contains duplicate entries"), there are two values for one cell. Then `pivot_table` with `aggfunc="mean"`, or first find out why.

:::sort
prompt: Which tool?
buckets: [merge, concat, melt, pivot]
items:
  - {text: "Add the city to each order", into: merge, why: "Look up by a key."}
  - {text: "Twelve monthly files become one table", into: concat, why: "The same columns, more rows."}
  - {text: "Columns `2024`, `2025`, `2026` should become one column `year`", into: melt, why: "The years are data, not names."}
  - {text: "A table with one column per region, for the printout", into: pivot, why: "Wide, for reading."}
:::

:::order
prompt: "Combine two tables without nasty surprises"
items:
  - "What is one row in each of them?"
  - "Is the key unique in the look-up table?"
  - "Does the key have the same type and the same spelling on both sides?"
  - "merge with how and validate"
  - "Compare the number of rows, count the ones without a partner"
why: "The first four steps take two minutes. Finding a doubled turnover in a report that's already been sent takes a day."
:::

:::video
youtube_id: TPivN7tpdwc
title: "Merging DataFrames in Pandas"
channel: Alex The Analyst
minutes: 22
why: "All kinds of join on two tiny tables, so you can follow every row."
:::

:::think
prompt: |
  Table `prices` contains a line for each **price change**: item, valid_from, price. Table `sales` contains item, date, qty. For each sale, you need the price that was valid **on that day**. A normal merge on `item` gives you all prices the item has ever had. What now?
answer: |
  Wanted is: the **last** change on or before the day of the sale. There's `merge_asof` for that:

  ```python
  prices = pd.DataFrame({"item": ["chai", "chai"],
                         "valid_from": pd.to_datetime(["2026-01-01", "2026-06-01"]),
                         "price": [10, 12]}).sort_values("valid_from")
  sales = pd.DataFrame({"item": ["chai", "chai"],
                        "date": pd.to_datetime(["2026-03-15", "2026-07-01"]),
                        "qty": [2, 1]}).sort_values("date")

  x = pd.merge_asof(sales, prices, left_on="date", right_on="valid_from", by="item")
  x["price"].tolist()             # [10, 12]
  ```

  Both have to be sorted by time. `by="item"` makes sure that only the same item is matched.

  This question occurs everywhere: exchange rate on the day of the booking, address on the day of delivery, price at the moment of the trade.

  And it's the basis of an important rule in machine learning: for training data, you may only use **what was known at that moment**. If you simply attached the current price or the current credit rating, the model would look into the future. Good in the test, useless in life.
:::
