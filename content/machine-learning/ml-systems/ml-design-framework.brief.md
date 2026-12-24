### What this is about
An ML design starts before the model: what is the goal, what is the simplest thing that works, and can it be served? You compare with a baseline and then check a design like a reviewer.

### What you need to know
- A **baseline** (majority class, a rule) shows whether the model earns its cost.
- **Accuracy** is the share of correct predictions.
- **Capacity**: keep 30% headroom, and survive losing one server.
- A system needs **labels** to learn from and a **fallback** when the model is unavailable.

### What you'll do
Run the first cell: 3,000 customers, their order history and whether they bought. Then do both tasks.

## Task 1
Write `baseline(train, test)`: accuracy on `test` of always predicting the commonest `bought` value in `train`.

Write `model(train, test)`: fit `LogisticRegression` on `past_orders` and `days_since` from `train`, return accuracy on `test`.

## Task 2
Write `check(design)`, with keys `qps`, `latency_ms`, `budget_ms`, `per_server_qps`, `servers`, `labels`, `fallback`. **Return** a sorted list of problems:
- `"latency"`: `latency_ms` exceeds the budget
- `"capacity"`: with one server gone, capacity is below `qps × 1.3`
- `"no labels"` / `"no fallback"`: that value is empty
