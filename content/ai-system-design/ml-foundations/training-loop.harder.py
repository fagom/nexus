# %% [task] Harder: survive a crash
# Write `train(steps, w, grad, lr, clip, checkpoint)`: gradient descent from step `checkpoint["step"]`
# (and its `"w"`) if the dict is not empty. Clip the gradient to the range ±`clip`, raise
# `FloatingPointError` on a non-finite gradient, and update `checkpoint` after every step.
# %% [starter]
def train(steps, w, grad, lr, clip, checkpoint):
    for _ in range(steps):
        w -= lr * grad(w)
    return w
# %% [solution]
import math

def train(steps, w, grad, lr, clip, checkpoint):
    start = 0
    if checkpoint:
        start, w = checkpoint["step"], checkpoint["w"]
    for step in range(start, steps):
        g = grad(w)
        if not math.isfinite(g):
            raise FloatingPointError("bad gradient")
        w -= lr * max(-clip, min(clip, g))
        checkpoint.update(step=step + 1, w=w)
    return w
# %% [check]
grad = lambda w: 2 * (w - 3)
full = train(50, 100.0, grad, 0.1, 5, {})
saved, calls = {}, [0]
def flaky(w):
    calls[0] += 1
    if calls[0] == 20:
        raise KeyboardInterrupt
    return grad(w)
try:
    train(50, 100.0, flaky, 0.1, 5, saved)
except KeyboardInterrupt:
    pass
assert saved["step"] == 19
assert train(50, 100.0, grad, 0.1, 5, saved) == full
assert abs(train(1, 100.0, grad, 0.1, 5, {}) - 99.5) < 1e-9, "clipped"
try:
    train(1, 0.0, lambda w: float("nan"), 0.1, 5, {})
    raise AssertionError("nan")
except FloatingPointError:
    pass
