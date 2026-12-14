## 1
At roughly 100 bytes a row that is 5 GB read for twelve rows. `EXPLAIN` shows it as a sequential scan.

## 2
The difference grows with the table.

## 3
A pattern starting with a wildcard, `LIKE '%ith'`, cannot use the order.

## 4
Check with `EXPLAIN` that no separate sort step remains.

## 5
Building an index on a large live table should be done concurrently, so writes are not blocked.
