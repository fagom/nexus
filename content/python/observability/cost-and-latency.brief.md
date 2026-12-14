### What this is about
"What did that cost, and why is it slow?" You total spending per model, report latency percentiles, and enforce a budget that holds when many requests arrive together.

### What you need to know
- Cost `= (input × input_price + output × output_price) / 1,000,000`.
- A growing history means input tokens grow every turn.
- **p95**: `np.percentile(values, 95)`.
- **Race condition**: two threads read the same total and both pass the check. `threading.Lock` prevents it.

### What you'll do
Run the first cell and watch input tokens climb. Then do both tasks.

## Task 1
Write `report(calls, prices)`: **return** `{"cost": total, "p50": ..., "p95": ..., "top": ...}`, where the percentiles are of `ms` and `top` is the model that cost the most.

## Task 2
Write `Budget(limit)` with `charge(user, cents)`.
- Negative amounts raise `ValueError`.
- If the user's total would pass `limit`, raise `OverBudget` and record nothing.
- It must stay exact with 50 threads at once. `spent[user]` holds the total.
