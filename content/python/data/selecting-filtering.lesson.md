---
title: Which rows, which columns?
level: beginner
minutes: 10
summary: "In a library you can ask for a title or for \"third book, second shelf\". pandas has a word for each. And a rule that spares you the most famous pandas mistake: choose and assign in one step."
outcomes:
  - Use loc and iloc correctly
  - Combine conditions
  - Change values safely
  - Know what the index is for
key_points:
  - loc by name, iloc by position. loc includes the end, iloc doesn't.
  - Combine conditions with & and |, each in brackets.
  - Always assign with one single loc. Two brackets one after the other do nothing.
  - Any selection behaves like a copy.
references:
  - {kind: docs, title: "Indexing and selecting data", url: "https://pandas.pydata.org/docs/user_guide/indexing.html", source: pandas, minutes: 25, why: "The complete chapter. As a reference, not to read through."}
  - {kind: docs, title: "Copy-on-Write", url: "https://pandas.pydata.org/docs/user_guide/copy_on_write.html", source: pandas, minutes: 10, why: "Why chained assignment never works any more, and what to write instead."}
  - {kind: docs, title: "How do I select a subset of a DataFrame?", url: "https://pandas.pydata.org/docs/getting_started/intro_tutorials/index.html", source: pandas, minutes: 10, why: "The third of the short tutorials, with pictures."}
interview:
  - q: loc or iloc?
    level: beginner
    a: "loc goes by labels, iloc by position. After a filter or a sort, that's no longer the same, the row with label 5 may be in position 0. A second difference, with loc the end of a slice is included, with iloc it isn't. I almost always use loc, as with it the code says what I mean. iloc I take for the first, last or every tenth."
  - q: What was the SettingWithCopyWarning, and what about it today?
    level: intermediate
    a: "It warned that I might be writing to a copy, for example with df[mask]['x'] = 1. Whether it worked depended on the internal memory layout. Since pandas 3, Copy-on-Write always applies. Every selection behaves like a copy, so chained assignment never changes the original, and there's a clear warning. The right way has always been the same, df.loc[mask, 'x'] = 1."
---
In a library, you can say: "The Hindi dictionary by Kamil Bulcke." Or: "The third book on the second shelf." Both lead to a book. But if somebody tidies up, only the first still leads to the same one.

:::compare
title: Two ways to point
tabs:
  - label: loc = by name
    text: |
      ```python
      df.loc["b", "price"]            # row b, column price
      df.loc["a":"b", ["item"]]       # a to b, INCLUDING b
      ```
  - label: iloc = by position
    text: |
      ```python
      df.iloc[1, 0]                   # second row, first column
      df.iloc[0:2]                    # 0 and 1, WITHOUT 2
      ```
      As with lists.
:::

```python
import pandas as pd

df = pd.DataFrame(
    {"item": ["chai", "samosa", "jalebi", "lassi"],
     "price": [15, 20, 30, 40], "qty": [2, 1, 4, 0]},
    index=["a", "b", "c", "d"],
)
df.loc["b", "price"]                  # 20
df.iloc[1, 0]                         # 'samosa'
```

## Columns

```python
df["price"]                           # one column: Series
df[["item", "price"]]                 # several: DataFrame (double brackets!)
```

The inner bracket is an ordinary list. `df.price` works too, but not for names with spaces, and not when there's a method with this name (`df.count`). In programmes, prefer `df["price"]`.

## Rows by condition

A comparison gives a column of True and False, the **mask**. It chooses the rows:

:::slides
title: The mask
frames:
  - title: "df[\"price\"] > 15"
    text: "A question to every row."
    viz:
      - {type: table, rows: [a, b, c, d], cols: [item, price, "> 15?"], cells: [[chai, 15, "False"], [samosa, 20, "True"], [jalebi, 30, "True"], [lassi, 40, "True"]], tones: {"0,2": bad, "1,2": found, "2,2": found, "3,2": found}}
  - title: "df[mask]"
    text: "Only the True ones remain. **The labels b, c, d stay with their rows.**"
    viz:
      - {type: table, rows: [b, c, d], cols: [item, price, qty], cells: [[samosa, 20, 1], [jalebi, 30, 4], [lassi, 40, 0]]}
  - title: "df.loc[mask, [\"item\", \"qty\"]]"
    text: "Rows and columns in one go. The form you'll need most."
    viz:
      - {type: table, rows: [b, c, d], cols: [item, qty], cells: [[samosa, 1], [jalebi, 4], [lassi, 0]]}
:::

Combine several:

```python
df[(df["price"] > 15) & (df["qty"] > 0)]       # and
df[(df["price"] < 20) | (df["qty"] == 0)]      # or
df[~(df["qty"] == 0)]                          # not
df[df["item"].isin(["chai", "lassi"])]         # one of these
df[df["price"].between(20, 30)]                # both ends included
df.query("price > 15 and qty > 0")             # the same as text
```

:::note
kind: warning
title: Don't forget the brackets
text: "`df[\"price\"] > 15 & df[\"qty\"] > 0` is read by Python as `df[\"price\"] > (15 & df[\"qty\"]) > 0`. The error message (\"The truth value of a Series is ambiguous\") doesn't give this away. The same with `and` instead of `&`."
:::

:::quiz
questions:
  - q: "After `top = df.sort_values(\"price\", ascending=False)`: what does `top.loc[\"a\"]` return?"
    options: ["Chai, the row with the label a, no matter where it is now", "The most expensive one", "An error", "The first row"]
    answer: 1
    why: "The label travels with it. The most expensive one is `top.iloc[0]`."
  - q: "`df.loc[0:3]` returns 4 rows with the default index. Why?"
    options: ["A bug", "Because of the header", "iloc is meant", "loc goes by names, and the end belongs to it: 0, 1, 2, 3"]
    answer: 4
    why: "With names, \"up to but not including\" would be impractical: who knows what comes after \"samosa\"?"
:::

## Changing values

All sold-out ones are to get the price 0. This looks logical:

```python
df[df["qty"] == 0]["price"] = 0        # does NOTHING
```

`df[df["qty"] == 0]` creates a new selection. You write into it, and then it's thrown away. The original stays as it is. Since pandas 3 there's a clear warning (`ChainedAssignmentError`).

In **one** step:

```python
df.loc[df["qty"] == 0, "price"] = 0    # this way
```

:::diagram
title: Two steps or one
nodes:
  df: db 0,1.6 df
  tmp: doc 4.6,0 Selection | temporary
  v1: note 9,0 "price = 0" | lost
  v2: note 4.6,3.2 "loc[rows, col] = 0"
links: ["df -> tmp: df[mask]", "tmp -> v1", "v2 ~> df: writes here"]
hot: [v2]
caption: "Above: you're writing on a photocopy. Below: in the book itself."
:::

And if you **want** to go on working with a selection, that's simple today: `cheap = df[df["price"] < 20]` and then `cheap["price"] = 1` changes only `cheap`. In old code you'll see a `.copy()` after it. It does no harm.

:::sort
prompt: Does this change the original df?
buckets: ["Yes", "No"]
items:
  - {text: "`df.loc[mask, \"x\"] = 1`", into: "Yes", why: "One step."}
  - {text: "`df[mask][\"x\"] = 1`", into: "No", why: "Two steps, the first makes a copy."}
  - {text: "`df[\"x\"] = df[\"x\"] * 2`", into: "Yes", why: "Assigns a column of df."}
  - {text: "`df.sort_values(\"x\")`", into: "No", why: "Returns a new one. `df = df.sort_values(\"x\")`."}
  - {text: "`s = df[\"x\"]; s.iloc[0] = 9`", into: "No", why: "Since pandas 3, s behaves like a copy."}
:::

## Quick answers

```python
df.nlargest(2, "price")                       # the two most expensive
df.sort_values(["qty", "price"])              # by qty, then price
df.set_index("item").loc["samosa", "price"]   # look up by a column
df.reset_index(drop=True)                     # number anew after filtering
```

:::order
prompt: "Read from the inside out: `df.loc[df[\"city\"].isin(north) & (df[\"age\"] > 30), [\"name\", \"city\"]]`"
items:
  - "Is the city one of those in the north? (mask 1)"
  - "Older than 30? (mask 2)"
  - "Both? (combined mask)"
  - "Take these rows, and of them only name and city"
why: "If it gets longer, give the masks names: `is_north = …`, `is_adult = …`. Then the last line reads like a sentence."
:::

:::video
youtube_id: Lw2rlcxScZY
title: "Python Pandas Tutorial (Part 4): Filtering - Using Conditionals to Filter Rows and Columns"
channel: Corey Schafer
minutes: 23
why: "Masks step by step, on real survey data."
:::

:::think
prompt: |
  You're to raise the price of all items in the category "sweets" by 10%, but only if they cost less than ₹50, and mark in a new column `changed` which ones were affected. Write it in such a way that the condition is there only once. Why does that matter?
answer: |
  ```python
  shop = pd.DataFrame({"item": ["jalebi", "barfi", "chai"],
                       "category": ["sweets", "sweets", "drinks"],
                       "price": [30.0, 60.0, 15.0]})

  hit = (shop["category"] == "sweets") & (shop["price"] < 50)
  shop["changed"] = hit
  shop.loc[hit, "price"] *= 1.10
  ```

  **Why only once?** If you wrote the condition again after the price change, some would no longer meet it: from ₹48 to ₹52.80, and so not "< 50" any more. The marker would be wrong. The mask in a variable records the state **before** the change.

  Two details:

  - `price` as a decimal number. With whole numbers (`int64`), pandas 3 raises an error if you try to write 33.0000001 into it. That's good: earlier it silently changed the type.
  - Before you overwrite: `shop.loc[hit]` and take a look. Counting (`hit.sum()`) costs nothing and prevents "oops, all 40,000".
:::
