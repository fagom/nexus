### What this is about
**LoRA** adapts a model without changing its weights: it learns two thin matrices whose product is added on top. You train one, then merge it safely.

### What you need to know
- The new weights are `W + A @ B`, with `A` of shape `(d, r)` and `B` `(r, d)`; `r` (the **rank**) is small.
- `W` stays frozen.
- With `G = X.T @ (X @ (W + A @ B) - Y) / len(X)`, the gradients are `G @ B.T` for `A` and `A.T @ G` for `B`.
- If `A` and `B` both start at zero, neither can ever move.

### What you'll do
Run the first cell: a 64×64 "pretrained" `W` and data needing a rank-2 change. Then do both tasks.

## Task 1
Write `train(r=2, steps=800, lr=0.01)` returning `(A, B)`. Start `A` with small random values and `B` at zero, and update both by gradient descent.

**Check expects** at least 95% of the error removed, `W` unchanged, and under a tenth as many trained numbers as `W` has.

## Task 2
Adapters are shipped as files and can be applied to the wrong model. Write `merge(base, adapter)`.
- `base` is `{"weight", "id"}`; `adapter` is `{"A", "B", "alpha", "base_id"}`. Here `A` is `(r, inputs)` and `B` `(outputs, r)`.
- **Return** a **new** array `weight + (B @ A) × alpha / r`.
- Raise `ValueError` if `base_id` differs or the shapes do not fit.
