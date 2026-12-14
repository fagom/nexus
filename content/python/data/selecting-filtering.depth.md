## Three ways in

`df.loc[rows, columns]` selects by label, `df.iloc[rows, columns]` by position, and `df[...]` is a shorthand that means columns for a name and rows for a mask. Label slices with `loc` include the end; position slices with `iloc` exclude it, as in Python.

## Combining conditions

Combine conditions with `&`, `|` and `~`, each comparison in parentheses, because these operators bind more tightly than comparisons. `and` and `or` raise an error on a Series. `isin` tests membership, `between` ranges (inclusive by default) and `str.contains` patterns, which treats its argument as a regular expression unless `regex=False`.

## Missing values

Any comparison with a missing value is false, so both `x > 5` and `x <= 5` omit those rows, and the two groups do not add up to the whole. With nullable types a comparison yields `<NA>`, which must be filled before use as a mask. Decide explicitly whether unknown rows belong in the result.

## Ordering and limiting

`sort_values` sorts by one or more columns; `nlargest` is cheaper when only the top few are wanted. Add a unique column as a final sort key so results are the same on every run.

## Worked example: an eligibility filter

```python
import pandas as pd

def eligible(customers: pd.DataFrame, today: pd.Timestamp) -> pd.DataFrame:
    active = customers["closed_at"].isna()
    old_enough = (today - customers["joined_at"]).dt.days >= 90
    spent = customers["spend"].fillna(0) >= 500
    opted_out = customers["opted_out"].fillna(True).astype(bool)
    mask = active & old_enough & spent & ~opted_out
    return (customers.loc[mask, ["customer_id", "spend"]]
            .sort_values(["spend", "customer_id"], ascending=[False, True]))
```

Each rule has a name, so a reviewer can check it against the written policy and a failing test points at one line. The two `fillna` calls record decisions: unknown spend counts as nothing, and an unknown consent flag counts as opted out, because contacting someone who refused is the worse mistake. `today` is a parameter, so the result can be reproduced next month.

## Performance and review

Boolean masks are vectorised, so several conditions over millions of rows are fast, while the same logic in `apply` with a function is slower by orders of magnitude. Filtering early reduces the memory every later step needs. For repeated lookups by the same key, set it as a sorted index once instead of scanning with a mask each time. In review, read each condition aloud against the requirement: "active, joined at least 90 days ago, spent 500 or more". Ask what happens exactly at each boundary and to a row with the value missing. Those two questions catch more defects than any amount of looking at the syntax.

## Decisions and trade-offs

- **One expression or named masks?** Named masks cost lines and buy reviewability.
- **`query` or boolean indexing?** `query` reads well; it is a string, which tools cannot check, and must never be built from user input.
- **Filter early** to reduce work later, unless a later step needs the full set for totals.
- **Fill or drop missing values?** Each changes the answer in a different way; choose per column.

## How it fails

- Missing values falling out of both a filter and its complement.
- `str.contains("a.b")` matching more than intended because of the regex.
- Forgetting parentheses and getting a confusing error.
- Using `iloc` after sorting and assuming labels moved with positions.
- A filter that returns nothing because of trailing spaces or different capitals.

## In production

Treat selection rules that affect customers or money as business logic: test each condition with rows on both sides of its boundary, including missing values. Log how many rows each rule removes, so a sudden change shows which one. When the source is a database, push the filter into a parameterised query and let an index do the work, rather than loading everything to keep a fraction.

## Debugging it

When a filter returns too few rows, count the rows that satisfy each condition on its own, then combined. Missing values are the usual culprit: a comparison with `NaN` is false, so those rows fail both a condition and its opposite. Stray spaces and differences in case make equal-looking strings unequal. Operator precedence bites when conditions are not each wrapped in parentheses.

## Testing it

Build a tiny frame with one row for every edge: exactly on the threshold, just either side, missing, and a duplicate. Assert on the identifiers selected, not only the count.

## Interview follow-ups

**Why `&` rather than `and`?** `and` asks for one truth value of a whole Series, which is ambiguous. `&` works element by element.

**How do you make filtering fast on large data?** Filter early, keep only needed columns, and let the database or the file format skip rows before they are loaded.

**What is the difference between sorting by index and by values?** One orders by labels, the other by column contents; a stable sort keeps earlier ordering among ties.

In shared code, give a long condition a name, such as `is_adult` or `recently_active`, and combine the names. The rule can then be read, reviewed and tested as a sentence.

## Check yourself

Write the filter for rows that are not cancelled, where a missing status counts as not cancelled. Then write the opposite, and confirm that the two counts add up to the total.
