### What this is about
Most data work is picking the right rows. Two traps: changing a copy and expecting the original to change (or the reverse), and missing values that match neither side of a condition.

### What you need to know
- `.loc` selects by label and condition; `.iloc` by position.
- Combine conditions with `&`, `|`, `~`, each in brackets.
- `df.loc[mask, "level"] += 1` changes exactly those cells.
- `NaN` compares False with everything, even itself: use `.isna()`.

### What you'll do
Run the first cells for both kinds of selection. Then do both tasks.

## Task 1
Write `promote(df, team)` returning a **copy** in which members of `team` with `level < 7` have `level + 1`.

## Task 2
Write `split(df, limit)` on the column `spend`, returning `(high, low, unknown)`:
- `high`: spend at least `limit`
- `low`: spend below `limit`
- `unknown`: spend missing

Every row must be in exactly one.
