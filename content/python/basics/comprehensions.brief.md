### What this is about
A comprehension builds a list, set or dictionary from a loop written in one line. It is everywhere in Python code. You use it to build an index, then to tally messy input.

### What you need to know
- List: `[x * 2 for x in xs if x > 0]`. Set: `{...}`. Dictionary: `{key: value for ...}`.
- Two `for`s read left to right: `for row in grid for c in row`.
- A **generator** can be read only once.
- `text.partition(",")` returns the part before, the separator (empty if absent) and the part after.

### What you'll do
Run the first cells, then do both tasks.

## Task 1
Write `index(words)` returning `{first letter: sorted words}`.
- Ignore empty strings.
- Lower-case everything and list each word once.

**Example:** `["Bee", "ant", "bat", "", "Ant"]` gives `{"a": ["ant"], "b": ["bat", "bee"]}`.

## Task 2
Write `totals(lines)`, where a good line is `"user,amount"` with a whole-number amount.

**Return** `(sums, rejected)`: `{user: total}` and the number of bad lines (no comma, no user, or an amount that is not an integer). `lines` may be a generator, so go through it only once.
