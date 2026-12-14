### What this is about
Every neural network learns the same way: make a prediction, measure how wrong it is, work out which direction would make it less wrong, take a small step, repeat. Here you do it for a straight line, `w * x + b`, so nothing is hidden.

### What you need to know
- **Loss** is one number for how wrong the model is. Here: the mean of `(prediction - y) ** 2`.
- A **gradient** says how the loss changes when a parameter grows. To reduce loss, move the opposite way.
- With `error = w * x + b - y`, the derivative with respect to `w` is the mean of `2 * error * x`, and with respect to `b` the mean of `2 * error`.
- The **learning rate** `lr` is the step size: `w = w - lr * dw`.

### What you'll do
Run the cells to create noisy data around `y = 3x + 2`. Write the gradients, then the loop, then make training survive a crash.

## Task 1
Fill in `gradients(w, b)` so it returns `(dw, db)`, the two derivatives of the loss, using the formulas above. `x` and `y` already exist.

**Check expects** your values to match a numerical estimate at three points.

## Task 2
Write `train(lr=0.1, steps=100)`. Start with `w = 0` and `b = 0`. In each step, get the gradients, move `w` and `b` against them, and append the new loss to `history`.

**Return** `(w, b, history)`, with one loss per step.

**Check expects** `w` near 3 and `b` near 2 after 200 steps, and a loss that fell. The cell after the task plots three learning rates.

## Task 3
Long training runs crash, so they save a **checkpoint** and resume from it. Write `train(steps, w, grad, lr, clip, checkpoint)` for a single weight. (This replaces your earlier `train`.)

- `grad(w)` returns the gradient; `checkpoint` is a dictionary.
- If `checkpoint` is not empty, start from `checkpoint["step"]` with `checkpoint["w"]`, ignoring the `w` passed in.
- **Clip** the gradient into the range `-clip` to `+clip` before stepping, so one huge value can't wreck the weight.
- If the gradient is `nan` or infinite, raise `FloatingPointError`.
- After every step, store `step` (steps completed) and `w` in `checkpoint`.

**Return** the final `w`. **Check expects** an interrupted and resumed run to give exactly the same result as an uninterrupted one.
