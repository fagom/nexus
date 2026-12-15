### What this is about
**Broadcasting** combines arrays of different shapes without loops. It is how similarity search is written, and it can also use up all your memory.

### What you need to know
- Shapes are compared from the right; a length of 1 stretches.
- `docs @ query` gives one dot product per row.
- **Cosine similarity** is the dot product divided by both vector lengths.
- `points[:, None, :] - centres[None, :, :]` compares every pair, needing points × centres × columns numbers.

### What you'll do
Run the first cells to see shapes combine. Then do both tasks.

## Task 1
Write `top_k(query, docs, k)`: the row numbers of the `k` rows most similar to `query` by cosine, best first.

## Task 2
Write `nearest(points, centres, block=1000)`: for each point the number of the closest centre (squared distance).
- Process at most `block` points at a time: the check limits memory to 60 MB for 200,000 points.
- Raise `ValueError` unless both are 2-D with the same number of columns.
