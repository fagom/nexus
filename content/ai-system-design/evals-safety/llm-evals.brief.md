### What this is about
Change a prompt and you need to know what got better and what broke. An **eval** is a set of cases with a grader. You write a code grader, find regressions and allow for randomness.

### What you need to know
- A **code grader** checks what can be checked exactly: valid JSON, allowed values, the right label.
- Separating **invalid** from **wrong** tells you what to fix.
- A **regression** is a case that passed before and fails now; an average can hide it.
- Models vary between runs, so run a case several times.

### What you'll do
Run the first cell to see three typical replies, only one of them usable. Then do both tasks.

## Task 1
Write `grade(output, expected)`:
- `"invalid"` if it is not JSON, has no `sentiment`, or the value is not `positive`, `negative` or `neutral`
- otherwise `"pass"` if it equals `expected`, else `"wrong"`

Write `compare(old, new)` over `{case: grade}`: the sorted cases that were `"pass"` in `old` and are not in `new`.

## Task 2
Write `flaky(runs)`, where `runs` is `{case: [True, False, ...]}`.

**Return** `(rate, unstable)`: the average of each case's pass rate, and the sorted ids that sometimes pass and sometimes fail. Raise `ValueError` if there are no cases or a case has no runs.
