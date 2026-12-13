# %% [lab] 25 | Gradient descent by hand
# Train a one-variable linear model with nothing but NumPy, so every part of a training loop is
# something you wrote: predictions, loss, gradients and the update.
# %% [md]
# Make some data that follows `y = 3x + 2` with noise. A fixed seed keeps runs repeatable.
# %%
import numpy as np

rng = np.random.default_rng(0)
x = rng.uniform(-1, 1, 200)
y = 3 * x + 2 + rng.normal(0, 0.3, 200)
x.shape, y.mean().round(2)
# %% [md]
# The model is `w * x + b`. The **loss** says how wrong it is: here, the mean squared error.
# %%
def loss(w, b):
    return float(np.mean((w * x + b - y) ** 2))

loss(0.0, 0.0)
# %% [task] Compute the gradients
# Write `gradients(w, b)` returning the partial derivatives of the loss with respect to `w` and `b`.
#
# With `error = w * x + b - y`, the loss is the mean of `error ** 2`.
# %% [starter]
def gradients(w, b):
    error = w * x + b - y
    dw = 0.0  # your code
    db = 0.0  # your code
    return dw, db


gradients(0.0, 0.0)
# %% [hint]
# The chain rule gives `2 * error * x` for `w`, averaged over the examples.
# %% [solution]
def gradients(w, b):
    error = w * x + b - y
    return float(np.mean(2 * error * x)), float(np.mean(2 * error))


gradients(0.0, 0.0)
# %% [check]
eps = 1e-5
for w, b in [(0.0, 0.0), (1.5, -1.0), (4.0, 3.0)]:
    want = ((loss(w + eps, b) - loss(w - eps, b)) / (2 * eps), (loss(w, b + eps) - loss(w, b - eps)) / (2 * eps))
    got = gradients(w, b)
    assert np.allclose(got, want, atol=1e-3), f"At w={w}, b={b} the gradients should be about {np.round(want, 3)}, got {np.round(got, 3)}"
# %% [task] Write the training loop
# Write `train(lr, steps)`: start at `w = b = 0`, repeatedly step **against** the gradient, and
# return `(w, b, history)` where `history` holds the loss after every step.
# %% [starter]
def train(lr=0.1, steps=100):
    w, b, history = 0.0, 0.0, []
    for _ in range(steps):
        pass  # your code
    return w, b, history


w, b, history = train()
print(w, b)
# %% [solution]
def train(lr=0.1, steps=100):
    w, b, history = 0.0, 0.0, []
    for _ in range(steps):
        dw, db = gradients(w, b)
        w, b = w - lr * dw, b - lr * db
        history.append(loss(w, b))
    return w, b, history


w, b, history = train()
print(w, b)
# %% [check]
w, b, history = train(0.1, 200)
assert len(history) == 200, "history needs one loss per step"
assert abs(w - 3) < 0.2 and abs(b - 2) < 0.2, f"Expected w near 3 and b near 2, got w={w:.2f}, b={b:.2f}"
assert history[-1] < history[0], "The loss should fall"
# %% [md]
# Now see what the learning rate does. Change the values and run again: too small crawls,
# too large overshoots.
# %%
import matplotlib.pyplot as plt

for lr in (0.01, 0.1, 0.9):
    plt.plot(train(lr, 60)[2], label=f"lr={lr}")
plt.yscale("log")
plt.xlabel("step")
plt.ylabel("loss")
plt.legend()
plt.show()
