### What this is about
A model can memorise its training data and still be poor on new data. This is **overfitting**. You fit curves of growing flexibility to noisy points and choose one honestly, using points the fit never saw.

### What you need to know
- A polynomial of higher **degree** can bend more. `np.polyfit(x, y, degree)` fits one, and `np.polyval(c, x)` evaluates it.
- **MSE** is the mean squared difference between prediction and truth.
- Fit on the **training** points (`tr`), choose settings on the **validation** points (`va`).
- **Early stopping**: stop training when validation loss has not improved for some epochs (`patience`).

### What you'll do
Run the first cell to plot 40 noisy points. `tr` and `va` hold alternate indexes. Then do the two tasks.

## Task 1
Write two functions.

`errors(degree)` fits a polynomial on the `tr` points only and returns `(train_mse, validation_mse)`.

`best_degree(max_degree=12)` returns the degree from 1 to `max_degree` with the **lowest validation** error.

**Check expects** training error to fall as degree rises, which is why it cannot be used to choose.

## Task 2
Write `stop_at(validation_losses, patience)`, as a training loop would see the losses, one epoch at a time.

**Return** `(best_epoch, stopped_epoch)`, counting from 0. Stop once `patience` epochs in a row have not improved on the best loss. If that never happens, `stopped_epoch` is the last one.

**Example:** `[5, 4, 3, 3.5, 3.6, 1]` with patience 2 gives `(2, 4)`. The 1 at the end is never seen.

`NaN` counts as no improvement. If no loss is a number, raise `ValueError`.
