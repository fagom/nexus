### What this is about
XOR is the classic problem no straight line can solve: the answer is 1 when exactly one input is 1. A network with one **hidden layer** can learn it. You write both directions of that network yourself.

### What you need to know
- **Forward pass:** `hidden = tanh(X @ W1 + b1)`, then `out = sigmoid(hidden @ W2 + b2)`.
- **Backpropagation** applies the chain rule from the output back. For squared error: `d_out = (out - y) * out * (1 - out)`, then `d_hidden = d_out @ W2.T * (1 - hidden**2)`.
- Each weight matrix moves by `-lr * (its input).T @ (its error)`; each bias by `-lr * error.sum(0)`.

### What you'll do
Run the first cell for the four XOR examples and random starting weights. Then do the tasks.

## Task 1
Write `forward(X)`, returning `(hidden, out)` with shapes `(rows, 8)` and `(rows, 1)`.

Write `train(steps=3000, lr=0.5)`, which repeatedly runs forward, computes the two error terms above and updates the global `W1, b1, W2, b2` (declare them `global`).

**Check expects** all four answers on the right side of 0.5 and a mean squared error below 0.02.

## Task 2
Classifiers output raw scores called **logits**. Turning huge logits into probabilities with `exp` overflows and the loss becomes `NaN`. Write `cross_entropy(logits, targets)`.

- `logits` has shape `(n, classes)`; `targets` holds the correct class number for each row.
- **Return** the mean of `-log(probability of the correct class)`.
- Stay finite for values like 1000: subtract each row's largest logit before `exp`.
- Raise `ValueError` for an empty batch or a target outside `0 .. classes-1`.
