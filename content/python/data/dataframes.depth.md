## The model

A DataFrame is a set of named columns sharing an index; each column is a Series with its own type. Operations are column-wise and aligned by index labels. Selecting with `df["a"]` gives a Series and `df[["a"]]` a DataFrame.

## Types decide everything

Numbers arriving as text, dates left as strings and identifiers read as integers cause most surprises. Say what you expect when loading: `dtype={"account": "string"}` keeps leading zeros, `parse_dates` converts dates, and nullable types such as `Int64` allow missing integers without becoming floats. `category` stores repeated strings once and saves much memory.

## Alignment and assignment

Arithmetic between Series matches labels, not positions. After filtering or sorting, two objects may no longer line up, and gaps appear as `NaN`. Prefer creating columns with `assign`, or `df.loc[mask, "col"] = value`. Chained assignment, such as `df[mask]["col"] = 1`, writes to a temporary copy; with copy-on-write, the default direction of modern pandas, it never changes the original.

## Worked example: loading orders safely

```python
import pandas as pd
from io import StringIO

raw = StringIO("order_id,amount,placed\n0001,19.99,2026-03-01\n0002,n/a,2026-03-02\n")
df = pd.read_csv(raw, dtype={"order_id": "string", "amount": "string"})

df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
df["placed"] = pd.to_datetime(df["placed"], format="%Y-%m-%d")

bad = df[df["amount"].isna()]
if len(bad) / len(df) > 0.5:
    raise ValueError(f"{len(bad)} of {len(df)} amounts unreadable")
df = df.dropna(subset=["amount"])
```

The identifier stays text, so `0001` does not become `1`. Converting the amount explicitly turns unreadable values into missing ones that can be counted and inspected, and the threshold stops the job if the file is mostly broken. Giving the date format avoids guessing between day and month.

## Testing transformations

Build small frames by hand in tests, with the awkward rows included: a missing value, a duplicate key, an unexpected category and an empty frame. `pandas.testing.assert_frame_equal` checks values, types, column order and index together, which catches changes a value-only check misses. Keep each transformation a function from frames to frames, with reading and writing at the edges, so the logic can be tested without files or a database. When a job is slow, measure before rewriting: most time usually goes into one row-wise `apply`, a repeated parse of dates or a merge on unsorted text keys, and each of those has a direct fix.

## Decisions and trade-offs

- **pandas or the database?** Filter and aggregate in the database when the data already lives there; bring back only what you need.
- **pandas or something else?** It works in memory on one core for most operations. Polars, DuckDB or Spark suit larger data.
- **CSV or Parquet?** CSV is readable and loses types. Parquet keeps types, compresses and reads selected columns.
- **Wide or long?** Long is easier to filter and group; wide is easier to read.

## How it fails

- A numeric column read as text, so `sum` concatenates.
- Index misalignment after filtering, filling a column with `NaN`.
- A column name typo creating a new column instead of an error.
- Iterating with `iterrows`, which is slow and can change types.
- Large integers turned into floats by a missing value, losing precision in identifiers.

## In production

Validate the schema on load: required columns, types, allowed ranges and uniqueness of keys. Fail the job with a clear message rather than publishing wrong figures. Log row counts in and out of each stage, so a silent loss is visible.

Memory is often several times the size of the file. Read only needed columns with `usecols`, use `chunksize` for big inputs and check `df.memory_usage(deep=True)`. Pin the library version, since defaults and behaviour change between major releases, and keep a small fixture file with awkward rows in the tests.

## Debugging it

Start with `df.info()`, `df.head()` and the number of rows before and after each step. A numeric column read as text, an index that no longer lines up, and a join that multiplied rows account for most wrong totals. Arithmetic between two Series aligns on labels, so unexpected missing values often mean the indexes differ, not the data.

## At larger sizes

pandas holds data in memory, and intermediate copies can need several times the file size. Read only the columns you need, set compact types, use categories for repeated strings, and process in chunks. When it still does not fit, push the aggregation into a database or use a tool built for out-of-core work.

## Interview follow-ups

**`loc` or `iloc`?** Labels against positions.

**Why avoid looping over rows?** It is slow and loses types. Use column operations, then `map` or `apply` only when nothing built in fits.

**How do you avoid modifying a copy by mistake?** Assign in one `loc` step, or take an explicit `copy()`.

In review, ask where the row count could change, which columns may contain missing values, and whether the code still works on an empty frame. An empty input often yields columns of the wrong type, which fails one step later.

## Check yourself

Given two Series with partly overlapping indexes, what does adding them produce, and how would you treat the missing side as zero? Then say how you would confirm that a column of prices really is numeric.
