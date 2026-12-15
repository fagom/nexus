### What this is about
An **embedding** is a list of numbers that stands for a meaning, so that similar things get similar numbers. You build simple ones by counting which words appear together, then search with them as a real system would.

### What you need to know
- A **co-occurrence matrix** has one row and column per word; each cell counts sentences containing both.
- `U, S, _ = np.linalg.svd(C)`; the first `dim` columns of `U * S` are compact vectors.
- **Cosine similarity** compares direction: the dot product divided by both lengths. 1 means the same direction.

### What you'll do
Run the first cell. It has eight short sentences about pets and vehicles, a sorted `vocab` and an `index` from word to row. Then do both tasks.

## Task 1
Write `vectors(dim=4)`: build the co-occurrence matrix from `corpus` (do not count a word with itself), factorise it and return an array of shape `(number of words, dim)`.

Write `nearest(V, word)`: return the **other** word whose vector has the highest cosine similarity to `word`'s.

**Check expects** the nearest word to "car" to be "truck", and the reverse.

## Task 2
A search index must not mix vectors made by different models: the numbers would be meaningless together. Write `neighbours(query, index, k)`.

- `query` is `{"vector": [...], "model": "m1"}`.
- `index` is a list of `{"id": ..., "vector": [...], "model": ...}`.
- **Return** up to `k` ids, most similar by cosine first.
- Raise `ValueError` if any entry has a different model or a different vector length.
- Skip entries whose vector is all zeros (cosine is undefined).
