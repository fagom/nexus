### What this is about
When a plugin does nothing, walk the install chain in order, read the validator's report, and read hook exit codes. You write those three tools as small functions.

### What you need to know
- The chain: marketplace added, plugin installed, enabled at the scope you expect, loaded without errors, session reloaded.
- A validator report ends in a verdict: passed, passed with warnings or failed.
- Exit 2 blocks; 126 means not executable; 127 means not found; other non-zero codes do not block.

### What you'll do
Run the cell to see a validator report. Then do the tasks.

## Task 1
Write `diagnose(facts)` returning likely problems in order.

## Task 2
Write `summarize_report(text)` returning the verdict, errors and warnings.

## Task 3
Write `explain_exit(code, stderr)` returning a kind and advice.
