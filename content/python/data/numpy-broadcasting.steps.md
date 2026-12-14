## 1
Shapes are compared from the last dimension backwards; they must be equal, or one must be 1. A `(100, 3)` array minus a `(3,)` mean subtracts per column without copying. A `(100, 1)` against `(100,)` silently gives `(100, 100)`, a classic bug.

## 2
The inner dimensions must agree: 100 rows of 8 features times 8 weights of 3 outputs gives `(100, 3)`. `*` multiplies element by element and `@` does matrix multiplication; mixing them up can still run and give nonsense. Check shapes with `assert` in pipelines.

## 3
With embeddings in a matrix of shape `(n, d)` and one query of length `d`, `scores = M @ q` gives all similarities at once, and `np.argsort(scores)[-5:]` the closest five. Normalise the rows first so the dot product is cosine similarity.
