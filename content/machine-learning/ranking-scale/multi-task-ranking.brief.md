### What this is about
A feed predicts clicks, likes and reports, then combines them into one value. And clicks mislead: things shown at the top get clicked more, whatever their quality.

### What you need to know
- **Position bias**: the click rate falls with position even for equal items.
- Traffic shown in random order lets you measure it.
- **Inverse propensity weighting**: count a click at a rarely-seen position for more (`click / bias`).
- A value formula is a weighted sum, with hard rules for serious harms.

### What you'll do
Run the first cell: 20,000 impressions with position, hidden quality and clicks. Then do both tasks.

## Task 1
Write `position_bias(position, click)`: an array of click rate at positions 1 to 10, divided by position 1's.

Write `debiased(position, click, bias)`: the mean of `click / bias[position - 1]`.

## Task 2
Write `value(preds, weights, prior)`, all dictionaries keyed by task.
- Sum `weight × prediction` over the tasks in `weights`.
- A missing or `NaN` prediction uses `prior[task]`.
- If `"report"` is weighted and predicted above 0.5, return negative infinity.
