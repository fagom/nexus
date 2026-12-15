### What this is about
To pick a few hundred items from millions, one network turns the user into a vector and another turns each item into one; similar means interested. You train a small version.

### What you need to know
- The score is the dot product of the two vectors.
- **In-batch negatives**: in a batch of (user, item) pairs, every other pair's item serves as a wrong answer. The right one is on the diagonal.
- Both sides must come from the **same model version**.
- New items have no history, so some places are reserved for them.

### What you'll do
Run the first cell: `pairs` lists which items each user liked. Then do both tasks.

## Task 1
Write `train(steps=600, lr=0.5, dim=8, batch=64)` returning tables `(U, I)` of shapes `(200, dim)` and `(300, dim)`. Each step: sample pairs, compute `U[u] @ I[i].T`, softmax each row, subtract the identity, and update the rows used (`np.add.at`).

Write `recall_at(U, I, k=20)`: the share of pairs whose item is in that user's top `k`.

**Check expects** recall@20 above 0.6.

## Task 2
Write `candidates(user, index, fresh, k)`.
- `user` is `{"vector", "version"}`; `index` is `{"version", "items": {id: vector}}`. Different versions raise `ValueError`.
- Take the best items by dot product, but give the last places to the ids in `fresh` (no duplicates, at most `k`).

**Return** `k` ids.
