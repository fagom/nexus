### What this is about
Type hints say what a function expects; tests prove what it does. A good test fails when the code is wrong, which is the part people skip.

### What you need to know
- Hints such as `items: list` document; Python does not enforce them.
- `assert condition` raises if the condition is false.
- Test the edges: empty input, limits, invalid values.
- A test for an error calls inside `try` and fails if nothing is raised.

### What you'll do
Run the first cells for a small function and its test. Then do both tasks.

## Task 1
Write `chunks(items, size)`, splitting a list into pieces of `size`; the last may be shorter. An empty list gives `[]`. A size below 1 raises `ValueError`.

## Task 2
Now you write the **test**. `test_clamp(clamp)` receives an implementation of `clamp(value, low, high)` and must pass for a correct one and fail for a broken one.

Broken versions forget the lower limit, the upper limit, or the `low > high` error, or wrongly reject `low == high`. So cover: inside, below, above, equal limits and reversed limits (which must raise `ValueError`).
