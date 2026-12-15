### What this is about
An **eval** is the test suite for behaviour that isn't exact. You run cases, score them, and decide whether a new version may ship.

### What you need to know
- Each case has an input and what the answer **must** contain.
- A crash is a failed case, not a crashed eval.
- An average can hide that a specific case broke.
- Some cases are **critical** and must always pass.

### What you'll do
Run the first cell: one of three answers is wrong. Then do both tasks.

## Task 1
Write `evaluate(system, cases)`: a case passes if `must` appears in `system(q)`, ignoring case. **Return** `{"score": share passed, "failed": [questions]}`; no cases scores 0.0.

## Task 2
Write `gate(before, after, critical)`, the first two being `{case id: passed}`.

**Return** `(ship, broken)`: `broken` lists ids that passed before and do not now, sorted. `ship` is True only if every earlier case is in `after`, the pass rate over them fell by no more than 0.02, and all `critical` cases pass.
