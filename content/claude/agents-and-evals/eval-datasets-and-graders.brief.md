### What this is about
An eval is cases, a runner and a grader. You clean a case set, grade outputs with deterministic checks that return reasons, and measure how well a model judge agrees with human labels.

### What you need to know
- A near-duplicate input (same words ignoring case and spacing) inflates scores; ids must be unique.
- Graders return `(passed, reason)`; use the cheapest check that can tell right from wrong.
- Raw agreement misleads on unbalanced labels; Cohen's kappa corrects for chance: `(po - pe) / (1 - pe)`.

### What you'll do
Run the cell to see a raw set. Then do the tasks: clean the cases, grade outputs, and compute kappa.

## Task 1
Write `build_cases(raw)` returning `(cases, problems)`.

## Task 2
Write `grade(case, output)` for exact, contains, regex and json_equals graders.

## Task 3
Write `cohens_kappa(a, b)` for two lists of labels.
