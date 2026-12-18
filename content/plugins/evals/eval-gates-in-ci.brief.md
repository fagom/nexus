### What this is about
You predict the runner's exit code, summarise its results file, and gate a pull request on per-case regression, with must-pass cases and a cost limit.

### What you need to know
- Exit 0 pass, 1 suite failure, 2 partial, 130 interrupted, 143 terminated.
- The results file has overall scores, per-case scores and deltas, and cost.
- Compare per case, because equal totals can hide a swap.

### What you'll do
Run the cell to see two result files. Then do the tasks.

## Task 1
Write `exit_code(result, threshold, load_errors, interrupted)`.

## Task 2
Write `summarize(result, threshold)` returning report lines.

## Task 3
Write `compare_runs(base, new, tolerance, max_cost_increase, must_pass)`.
