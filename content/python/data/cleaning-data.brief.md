### What this is about
Raw data has stray spaces, mixed case, impossible dates and duplicates. You turn it into something you can trust, without losing track of what was thrown away.

### What you need to know
- `.str.strip().str.lower()` works on a whole text column.
- `errors="coerce"` in `pd.to_numeric` and `pd.to_datetime` turns bad values into missing.
- `dropna(subset=[...])`, `drop_duplicates(column, keep="first"/"last")`.
- ISO dates (`2026-02-01`) sort correctly as text.

### What you'll do
Run the first cells to inspect a messy table. Then do both tasks.

## Task 1
Write `clean(df)` for columns `email`, `age`, `joined`:
1. Strip and lower-case `email`; drop rows without one.
2. Make `age` numeric and `joined` a date; bad values become missing.
3. Keep the first row per email and reset the index.

## Task 2
Write `dedupe(df)` with columns `email` and `updated`.

**Return** `(kept, rejected)`: rejected are rows with no email or no `@`. In `kept`, emails are stripped and case-folded, with only the **newest** row for each.
