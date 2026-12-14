## 1
The frame is split into one group per distinct combination, a function is applied to each, and results are combined. Rows with a missing key are dropped by default; pass `dropna=False` to keep them. The keys become the index unless you set `as_index=False`.

## 2
Each output column is named with its source column and function, so the result reads clearly and needs no renaming. One row per group comes back. `count` ignores missing values while `size` counts every row, a frequent cause of totals that do not match.

## 3
`transform` returns a result of the same length as the input, with each row receiving its group's total. Dividing gives each sale's share of its region without a merge. Shares within a region should add to 1, which is a quick check.
