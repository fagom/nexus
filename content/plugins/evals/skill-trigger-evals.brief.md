### What this is about
`claude plugin eval` runs cases from `evals/`. You check a case's settings and graders, assert that a skill fired from a trace, and turn repeated runs into a pass rate per request.

### What you need to know
- A case is `prompt.md` plus `graders/*.md`; unknown keys, no graders and bad grader types fail at load.
- A `tool_used` grader on the `Skill` tool asserts that a skill fired; `max: 0` asserts it did not.
- Judge routing by a rate over several runs.

### What you'll do
Run the cell to see a trace. Then do the tasks.

## Task 1
Write `check_case(front, graders)` returning errors.

## Task 2
Write `skill_fired(trace, skill, min, max)`.

## Task 3
Write `trigger_table(rows, threshold)` returning per-request rates and pass counts.
