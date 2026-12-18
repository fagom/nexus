### What this is about
A regression gate compares a baseline run with a candidate run and returns pass or fail with reasons. You score runs, compare them case by case with tolerance, must-pass and cost rules, and find flaky cases from repeated runs.

### What you need to know
- Compare per case id, on the ids both runs have; list regressions and fixes.
- Rules: fail when the pass rate drops by MORE than the tolerance, when a must-pass case fails, or when cost grows beyond the allowance.
- A flaky case passes sometimes; never retry until it passes.

### What you'll do
Run the cell to see two runs. Then do the tasks: score a run, compare two runs, and classify cases across repeated runs.

## Task 1
Write `score(results)` returning the pass rate, the rate by tag and the total cost.

## Task 2
Write `compare(base, new, tolerance=0.02, max_cost_increase=0.2, must_pass=())`.

## Task 3
Write `stable_results(runs)` returning a status and a rate for each case id.
