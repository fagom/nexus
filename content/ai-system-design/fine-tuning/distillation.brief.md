### What this is about
**Distillation** trains a small, cheap model to copy a large one. The large **teacher** gives a probability for every class, which teaches the **student** more than a single right answer. In production the hard cases can still go to the teacher.

### What you need to know
- **Temperature** `T` divides the scores before softmax: higher `T` gives softer probabilities.
- The student minimises cross-entropy against the teacher's probabilities.
- Its gradient is `T × X.T @ (softmax(X @ W / T) - targets) / len(X)` (scaled by `T` as given).
- **Routing** sends low-confidence requests to the bigger model, within a budget.

### What you'll do
Run the first cell for data and the teacher's weights. Then do both tasks.

## Task 1
Write `soft_targets(T=2.0)`: the teacher's probabilities `softmax(X @ teacher_w / T)`.

Write `distil(targets, T=2.0, steps=500, lr=1.0)`: start `W` (shape 5×3) at zeros, improve it with the gradient above and return it.

**Check expects** the student to pick the teacher's class on more than 97% of rows.

## Task 2
Write `route(probabilities, threshold, budget)`, where each row holds the student's probabilities for one request.
- A request is unsure if its **top** probability is below `threshold`.
- If more are unsure than `budget`, take the least confident.

**Return** their positions, sorted.
