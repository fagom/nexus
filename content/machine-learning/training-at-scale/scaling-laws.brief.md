### What this is about
Labs forecast how good a big model will be from small training runs, because loss falls along a smooth curve as compute grows. You fit that curve, then stop yourself trusting it too far. The measurements are made up.

### What you need to know
- The model: `loss = floor + a × (compute / 1e18) ** -b`. The **floor** (1.8 here) is where loss levels off.
- A power law is a straight line in log space: `log(loss - floor) = log(a) - b × log(compute / 1e18)`.
- `slope, intercept = np.polyfit(x, y, 1)` fits a straight line.

### What you'll do
Run the first cell to see five measurements, then do both tasks.

## Task 1
Write `fit(compute, loss, floor=1.8)` returning `(a, b)` using a straight-line fit in log space.

Write `compute_for(target, a, b, floor=1.8)`: the compute needed to reach the loss `target`, by solving the formula for `compute`.

**Check expects** `b` near 0.3 and `a` near 40.

## Task 2
Write `predict(sizes, losses, target, max_factor=10)`: fit `loss = a × size^b` (no floor this time) in log space and return the predicted loss at size `target`.

Raise `ValueError` when the forecast would not be trustworthy:
- fewer than three points (or lists of different length)
- any size, loss or target that is zero or negative
- a target more than `max_factor` times the largest size measured
