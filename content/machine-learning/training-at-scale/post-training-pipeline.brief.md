### What this is about
Each model release is built from human preference data and must pass checks before shipping. An overall score can rise while safety or one language gets worse.

### What you need to know
- A preference **pair** says which of two answers is better; identical or contradictory pairs are noise.
- A **release gate** compares each metric with the current model.
- A **slice** is a subset (a topic, a language); check each one.
- A slice with no results is not a pass.

### What you'll do
Run the first cell for four raw pairs. Then do both tasks.

## Task 1
Write `usable(pairs)`: drop pairs whose `chosen` equals `rejected`, and **every** pair of a prompt where the same two answers were preferred both ways.

Write `gate(metrics, baseline, limits)`: **return** the sorted names in `limits` where the metric fell below the baseline by more than the limit.

## Task 2
Write `release(before, after, max_drop)`, each `{slice: (passed, total)}`.

**Return** the sorted slices of `before` that block release: missing from `after`, with no cases there, or with a pass rate down by more than `max_drop`.
