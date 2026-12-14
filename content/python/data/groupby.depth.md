## Split, apply, combine

`groupby` partitions rows by key, applies a function to each group and assembles the results. `agg` returns one row per group, `transform` returns a value for every original row (useful for "share of the group total"), and `filter` keeps or drops whole groups. `apply` can do anything and is much slower than the built-in aggregations.

## Named aggregation

`df.groupby("region").agg(orders=("id", "count"), revenue=("amount", "sum"))` gives clear column names. `count` skips missing values, while `size` counts rows; `nunique` counts distinct values.

## Keys

By default rows with a missing key are dropped; `dropna=False` keeps them as their own group. Categorical keys may produce a row for every category, including empty ones, controlled by `observed`. `as_index=False` keeps keys as ordinary columns.

## Ratios and averages

An average of group averages is not the overall average unless groups are the same size. Compute ratios from summed numerators and denominators. A median or percentile cannot be combined from per-group medians at all.

## Worked example: conversion by channel

```python
import pandas as pd

def conversion(visits: pd.DataFrame) -> pd.DataFrame:
    out = (visits.groupby("channel", dropna=False, as_index=False)
           .agg(visitors=("visitor_id", "nunique"),
                buyers=("buyer_id", "nunique"),
                revenue=("amount", "sum")))
    out["conversion"] = out["buyers"] / out["visitors"]
    out["share_of_revenue"] = out["revenue"] / out["revenue"].sum()
    out["small_sample"] = out["visitors"] < 100
    return out.sort_values(["visitors", "channel"], ascending=[False, True])
```

`nunique` counts people, not page views, and ignores the missing `buyer_id` of those who did not buy. Unknown channels stay visible in their own row, so totals match the input. The flag marks rates computed from too few people to trust, which stops a channel with two visitors and one sale being reported as the best performer.

## Performance and checking

Built-in aggregations such as `sum` and `nunique` run in compiled code; a Python function passed to `apply` is called once per group and becomes very slow with millions of small groups. Sorting is often unnecessary, so `sort=False` saves work on large keys. To check a report, reconcile totals, spot-check one group by filtering the raw rows by hand, and test with a key that has a single row, since a standard deviation of one value is missing and often surprises the code downstream. Write down what each metric counts, including what is excluded, next to the code that computes it.

## Decisions and trade-offs

- **Aggregate in the database or in pandas?** The database avoids moving raw rows.
- **Precompute summaries** for dashboards, at the price of staleness and of deciding how to handle late data.
- **Mean or median?** Skewed data such as latency or income needs percentiles.
- **Exact or approximate distinct counts?** Exact counting needs memory proportional to the number of values.

## How it fails

- Rows with missing keys vanishing, so the report does not add up to the total.
- Averaging ratios and getting a figure that contradicts the raw numbers.
- Grouping on unnormalised text, splitting one city into three.
- Simpson's paradox: every segment improves while the total falls, because the mix changed.
- A join before grouping that duplicated rows and doubled the sums.

## In production

Reconcile: assert that grouped totals equal the input total. Version metric definitions in one place, so two dashboards cannot disagree about what an "active user" is. State the time zone used to group by day. For large data, aggregate in chunks using sums and counts, which combine correctly, and handle percentiles with a tool designed for it.

## Debugging it

Compare the sum of group totals with the grand total. A difference often means rows with a missing key were excluded, which is the default. Too many groups usually means keys that differ by case or spacing. A surprising average often comes from averaging averages: recompute from sums and counts.

## Testing it

Use a frame small enough to total by hand, with a group of one row, a missing key and a zero denominator. Assert the whole resulting table, including column names, so a change in aggregation is noticed.

## At larger sizes

High-cardinality keys make large results, and categorical keys can produce every combination unless you ask for observed ones only. Aggregating in the database is usually cheaper than moving the rows to Python first.

## Interview follow-ups

**`agg`, `transform` or `filter`?** One row per group, a value for every original row, or keeping whole groups that meet a condition.

**How do you get the top item per group?** Sort and take the first rows of each group, or rank within the group and filter.

## Explaining a number

Before publishing an aggregate, be able to say which rows went in, which were left out and why, and what the denominator is. Show the group size next to each rate: a 100 per cent conversion from two visitors should not rank above 30 per cent from ten thousand. Set a minimum size, or show an interval. Check whether the overall figure and the per-group figures point the same way, since a change in the mix of groups can reverse a trend that holds inside every group.

## Check yourself

How would you compute, for every order, its share of that customer's total, without a separate join? The answer uses `transform`.
