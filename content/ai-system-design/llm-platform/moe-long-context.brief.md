### What this is about
A **mixture of experts** model has many sub-networks and a **gate** that picks a few per token, so it runs only part of itself. If the gate favours one expert, that expert's hardware becomes the bottleneck.

### What you need to know
- Gate scores are `tokens @ gate`: one row per token, one column per expert.
- **Top-k routing** sends each token to its `k` best experts.
- `np.argsort(-scores, axis=1)[:, :k]` and `np.bincount` help.
- **Imbalance** = busiest expert's load ÷ average load.

### What you'll do
Run the first cell: 1,000 tokens and a gate that favours expert 0. Then do both tasks.

## Task 1
Write:
- `route(tokens, gate, k=2)`: an `(n, k)` array of expert ids, best first.
- `load(ids, n_experts=8)`: tokens per expert.
- `imbalance(load)`: maximum over mean.

## Task 2
Real experts have limited room. Write `route(scores, capacity)`: each token, in order, goes to its best expert that still has fewer than `capacity` tokens. **Return** one expert per token, `-1` if all are full.
