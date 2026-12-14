### What this is about
Real files contain bad rows, and programs crash half-way through writing. You keep the good data while reporting the bad, then save a file so a crash cannot destroy it.

### What you need to know
- `try` / `except ValueError` handles the errors you expect; `finally` always runs.
- `int(None)` raises `TypeError`, not `ValueError`.
- Opening a file with `"w"` empties it at once.
- The safe way: write a **temporary file** in the same folder, then `os.replace` it over the old one.

### What you'll do
Run the first cells: they create a CSV file with one bad value. Then do both tasks.

## Task 1
Write `load(rows)`, rows being dictionaries with `id` and `qty` strings.

**Return** `(total, errors)`: the sum of the quantities that are whole numbers, and the ids of the others.

## Task 2
Write `save(path, data, dump=json.dump)`, calling `dump(data, file)` to write.

If `dump` raises part way, the old file must be unchanged, no temporary file may remain and the error must still reach the caller. `tempfile.mkstemp(dir=...)` creates the temporary file.
