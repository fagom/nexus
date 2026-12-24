### What this is about
What someone did last says a lot about what they want next: after a phone and a case, a charger. You recommend from recent actions, then build the input sequence without using the future.

### What you need to know
- A **transition count** says how often item B followed item A.
- `P(next | item)` is that count over all that followed the item.
- **Decay** gives older actions less weight: `decay ** age`.
- Logs contain duplicates and arrive out of order.

### What you'll do
Run the first cell for a few shopping sessions. Then do both tasks.

## Task 1
Write `fit(sessions)`: counts of which item followed which.

Write `recommend(counts, history, k=2, decay=0.5)`: each candidate scores the sum over history items of `decay ** age × P(candidate | item)`, where the latest item has age 0. Skip items already in history. **Return** up to `k`, highest first (ties by name).

## Task 2
Write `sequence(events, now, length)`, events being `(time, event_id, item)`.
- Use only events before `now`, one per `event_id`, in time order.
- **Return** the last `length` items, oldest first, padded in front with `0`.
