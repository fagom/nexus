## 1
A left join keeps every order and fills customer columns with NaN where none matches. If `customer_id` repeats in the customers table, orders are duplicated and totals inflate. Pass `validate="many_to_one"` to be told, and compare row counts before and after.

## 2
`pd.concat([jan, feb], ignore_index=True)` stacks rows, matching columns by name. A column present in only one table is filled with NaN in the other, so a typo in a header creates two half-empty columns. Collect frames in a list and concatenate once, not in a loop.

## 3
Wide data has a column per month; long data has a `month` column and a `value` column. `melt` goes wide to long and `pivot_table` goes back, aggregating duplicates. Long form lets one groupby or one plotting call handle any number of months.
