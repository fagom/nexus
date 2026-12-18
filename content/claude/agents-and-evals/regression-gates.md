## The gate

Run the same cases against the baseline (the current prompt, model and tools) and the candidate, grade both, and decide. Store results per case: `id`, `passed`, `tag`, `cost`.

## Rules

1. **Tolerance** on the overall pass rate, for example fail if it drops by more than two points.
2. **Must-pass cases**: safety cases, past incidents and key flows must pass, with no tolerance.
3. **Cost and latency**: fail if cost grows beyond an allowance.
4. **Report** regressions and fixes by id so reviewers see what changed.

## In CI

Run the eval on every change to a prompt, tool, model setting or schema. Make the job deterministic where possible (pinned versions, fixed inputs), post the table as a comment, and let a human override with a written reason.
