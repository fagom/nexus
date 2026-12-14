# %% [task] Harder: stop before overfitting
# Write `stop_at(validation_losses, patience)`: return `(best_epoch, stopped_epoch)` (0-based), stopping
# after `patience` epochs without improvement; `NaN` counts as no improvement. Raise `ValueError` if no
# loss is a number.
# %% [starter]
def stop_at(validation_losses, patience):
    best = validation_losses.index(min(validation_losses))
    return best, len(validation_losses) - 1
# %% [solution]
def stop_at(validation_losses, patience):
    best, best_loss, waited = None, float("inf"), 0
    for i, loss in enumerate(validation_losses):
        if loss < best_loss:
            best, best_loss, waited = i, loss, 0
        else:
            waited += 1
            if waited >= patience:
                break
    if best is None:
        raise ValueError("no usable loss")
    return best, i
# %% [check]
assert stop_at([5, 4, 3, 3.5, 3.6, 1], 2) == (2, 4), "it does not see the future"
assert stop_at([float("nan"), 2, float("nan"), float("nan")], 2) == (1, 3)
assert stop_at([3, 2, 1], 5) == (2, 2)
try:
    stop_at([float("nan")], 1)
    raise AssertionError("nothing usable")
except ValueError:
    pass
