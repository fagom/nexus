### What this is about
Train a model on information that did not exist at the time of the event and it looks brilliant offline, then fails live. A **feature store** prevents this **leakage** with point-in-time joins.

### What you need to know
- A **point-in-time join** gives each event the latest feature value known **at or before** its time.
- `pd.merge_asof(left, right, on="ts", by="user", direction="backward")` does this; both sides must be sorted by `ts`.
- Online, a value takes time to arrive, and an old value may be worse than none.

### What you'll do
Run the first cell: note how a plain merge pairs events with future values. Then do both tasks.

## Task 1
Write `training_set(events, features)`: add to each event the latest `orders` value recorded at or before its timestamp, or missing if none. Keep the events in their original order.

## Task 2
Write `lookup(history, at, max_age, delay)`, where `history` is a list of `(event_time, value)` in any order.

A value is usable at time `at` if it has **arrived** (`event_time + delay <= at`) and is **not too old** (`at - event_time <= max_age`). **Return** the usable value with the newest event time, or `None`.
