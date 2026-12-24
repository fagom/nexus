### What this is about
A training job that runs every night must refuse bad data, promote a model only when it is better, and survive a failure without repeating finished work.

### What you need to know
- **Data validation** compares a new batch with what you expect.
- Require a real margin before replacing the production model.
- A pipeline is a set of **stages** with dependencies.
- A run is **idempotent** if running it again skips what already succeeded.

### What you'll do
Run the first cell for a reference table and a suspicious batch. Then do both tasks.

## Task 1
Write `validate(batch, reference)`, returning a sorted list from:
- `"age_missing"`: more than 10% of ages missing
- `"age_range"`: any age below 0 or above 120
- `"new_city"`: a city not seen in `reference`

Write `promote(candidate, production, problems)`: True only with no problems and `candidate` at least 0.005 above `production`.

## Task 2
Write `run(stages, done, store)`, where stages are `(name, deps, fn)` in any order and `done` is unused.
- Run a stage once all its dependencies are in `store`, calling `fn({dep: store[dep]})`.
- Skip stages already in `store`; store a result only on success.
- A failure blocks the stages depending on it, not the others.

**Return** the sorted names that did not complete.
