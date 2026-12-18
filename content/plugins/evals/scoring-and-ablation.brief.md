### What this is about
You compute run and case scores like the plugin eval runner, apply a threshold, and measure a plugin's contribution with a with-and-without comparison.

### What you need to know
- Run score is the weighted fraction of graders that passed; case score is the mean over runs.
- A case passes at `--threshold` (default 1.0); compare the unrounded mean.
- In a two-arm run, `with-only` graders are excluded; the delta never changes the exit code.

### What you'll do
Run the cell to see three graders. Then do the tasks.

## Task 1
Write `run_score(passed, graders)`.

## Task 2
Write `case_score(runs, graders)` and `case_passes(runs, graders, threshold)`.

## Task 3
Write `ablation(with_runs, without_runs, graders)` returning with, without and delta.
