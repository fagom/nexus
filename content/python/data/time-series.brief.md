### What this is about
With data over time, the easiest mistake is using information from the future, or even from today, to predict today. You build features that cannot.

### What you need to know
- `rolling(n)` looks at the current row and the `n-1` before it.
- `shift(1)` moves values down a row, so "current" means yesterday.
- `resample("W")` groups by week.
- A missing day is not zero: `asfreq("D")` inserts it as missing.

### What you'll do
Run the first cells for weekly sums and a rolling mean. Then do both tasks.

## Task 1
Write `previous_mean(s, n)`: for each day, the mean of the `n` days **before** it. The first `n` entries are missing.

## Task 2
Write `baseline(series, window=3)` for a daily series that may have gaps: for every calendar day from first to last, the **median of the previous** `window` days. Require at least 2 known values, otherwise missing.
