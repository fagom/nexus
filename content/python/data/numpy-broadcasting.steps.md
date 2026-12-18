## 1
### Rules: align from the right

Imagine a **festival rate card** pasted on a shop wall: one row listing three discount percentages for Diwali, Dussehra and Holi. The shopkeeper has a pile of three price tags for chai, samosa and jalebi. To work out every price under every offer he doesn't copy the rate card three times onto three walls; he simply **reads the same card against each tag**. NumPy's **broadcasting** is that: when two arrays have different shapes, it *virtually stretches* the smaller one to line up with the bigger one, without making real copies, so you can combine a column with a row, or a matrix with a single row of averages, in one expression.

The caption: *"A dimension of size 1 stretches to match."* The picture shows one box: `(3, 1)`, an example shape of a column that will be stretched.

### Why we need it

In the previous lesson, `a - a.mean()` subtracted *one number* from every element. What if we want to subtract a **different average from each column** of a table with 1,000 rows? We have a `(1000, 3)` array and a `(3,)` array of column means. Broadcasting handles it, without a loop and without building a `(1000, 3)` copy of the means yourself.

```python
import numpy as np

X = np.array([[1, 2],
              [3, 4],
              [5, 6]])                 # shape (3, 2): 3 rows, 2 columns
col_means = X.mean(axis=0)             # [3. 4.]  shape (2,)
print(X - col_means)
# [[-2. -2.]
#  [ 0.  0.]
#  [ 2.  2.]]
```

Each column now averages zero. This **centring** of data is one of the first steps of many machine-learning methods.

### The two rules

NumPy compares the two shapes **from the rightmost dimension to the left**:

1. **Align the shapes on the right**; if one has fewer dimensions, treat the missing leading dimensions as size 1
2. For each pair of dimensions, they are **compatible** if they are **equal**, or **one of them is 1**. A size-1 dimension is stretched to match the other. If neither holds, it is an error

The result's shape takes the larger size in each position.

| A shape | B shape | Compatible? | Result shape | Why |
|---|---|---|---|---|
| `(3,)` | `(3,)` | Yes | `(3,)` | Equal |
| `(3, 2)` | `(2,)` | Yes | `(3, 2)` | `(2,)` → `(1, 2)` → stretched down the rows |
| `(3, 2)` | `(3, 1)` | Yes | `(3, 2)` | The size-1 column is stretched across |
| `(3, 1)` | `(1, 4)` | Yes | `(3, 4)` | Both stretch (an outer combination) |
| `(3, 2)` | `(3,)` | **No** | error | Rightmost 2 vs 3: not equal, neither is 1 |
| `(5, 1, 4)` | `(3, 1)` | Yes | `(5, 3, 4)` | Align right: 4/1, 1/3, 5/(missing) |
| `(3,)` | `(4,)` | **No** | error | 3 vs 4 |

### Seeing the stretch: column plus row

```python
col = np.array([[1], [2], [3]])        # shape (3, 1)
row = np.array([10, 20, 30, 40])       # shape (4,)  → treated as (1, 4)

print(col + row)
# [[11 21 31 41]
#  [12 22 32 42]
#  [13 23 33 43]]
print((col + row).shape)               # (3, 4)
```

Trace the stretch: `col` is `(3, 1)`: its single column is repeated across 4 columns. `row` becomes `(1, 4)`: its single row is repeated down 3 rows. Each cell `[i, j]` is `col[i] + row[j]`, so this builds **every combination** of one item from each: a multiplication table, a grid of price × offer, or all pairwise distances. This is the cleverest use of broadcasting.

```
 col (3,1)        row (1,4)           result (3,4)
 [1]              [10 20 30 40]       [11 21 31 41]
 [2]    +                      =      [12 22 32 42]
 [3]                                  [13 23 33 43]
```

No copies were actually made: NumPy walks the same memory repeatedly using a zero "stride" along the stretched axis, so a broadcast is cheap in memory (the **result** is real, but the stretched inputs aren't materialised).

### Adding a row to every row of a matrix

```python
a = np.arange(6).reshape(2, 3)         # [[0 1 2] [3 4 5]]
print(a + np.array([10, 20, 30]))
# [[10 21 32]
#  [13 24 35]]
```

`(2, 3)` and `(3,)` → align right: 3 and 3 match; the missing leading dimension of the second is treated as 1 and stretched over the 2 rows.

### The classic error

```python
np.ones((3, 2)) + np.ones(3)
# ValueError: operands could not be broadcast together with shapes (3,2) (3,)
```

Aligned on the right, the last dimensions are 2 and 3: unequal and neither is 1. This is a *shape* mistake, usually a sign that you've mixed up rows and columns. The fix is to **add an axis** so the shapes line up the way you meant:

```python
v = np.ones(3)                 # shape (3,)
v_col = v[:, np.newaxis]       # shape (3, 1)   (np.newaxis is None; v.reshape(3, 1) is the same)
print((np.ones((3, 2)) + v_col).shape)   # (3, 2)   now each ROW gets its own value added
```

Memorise: **`x[:, None]` makes a column; `x[None, :]` makes a row**. Adding a different number to each *row* needs a `(n, 1)` column; adding a different number to each *column* needs a `(m,)` or `(1, m)` row.

### `keepdims`: making aggregates broadcast cleanly

When you reduce along an axis, the axis disappears and the shape changes; `keepdims=True` keeps it as size 1, ready to broadcast back:

```python
M = np.array([[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]])     # (3, 2)
row_sums = M.sum(axis=1, keepdims=True)                 # (3, 1) → [[3.] [7.] [11.]]
print(M / row_sums)                                      # each row now sums to 1
```

Without `keepdims`, `M.sum(axis=1)` has shape `(3,)`, and dividing `(3, 2)` by `(3,)` fails (2 vs 3). With it, the `(3, 1)` column stretches across each row. Row-normalising like this is how you turn counts into probabilities (a softmax or a "share of each row" calculation).

### Reading the diagram

One box: `(3, 1)`. **A shape of `(3, 1)` is a column with one value per row; the box represents exactly the kind of array that broadcasting will stretch sideways to meet a wider partner.** Say what shape results from adding a `(3, 1)` array and a `(1, 4)` array, and which dimension each one stretches.

### What an interviewer will push on

*"Explain NumPy broadcasting."* "When arrays have different shapes, NumPy aligns the shapes from the right and treats dimensions as compatible if they are equal or one of them is 1; size-1 dimensions are virtually stretched to match, giving a result of the larger size per axis, with no real copies of the inputs, and an error if any dimension pair is incompatible."

*"What shape results from `(3, 1) + (1, 4)`?"* "`(3, 4)`: the column stretches across four columns and the row stretches down three rows, so every cell combines one value from each; it is the basis of grid and pairwise computations."

> **New words**
> - **Broadcasting:** virtually stretching size-1 dimensions to match.
> - **Compatible dimensions:** equal, or one of them is 1.
> - **`np.newaxis` / `None`:** inserts a new size-1 axis.
> - **`keepdims`:** keep a reduced axis as size 1.
> - **Centring:** subtracting the mean so data averages zero.
> - **Stride:** how far memory moves to the next element along an axis.
> - **Outer combination:** every pair from two lists.
> - **Normalising:** rescaling so values sum to 1 or have unit size.

### Check yourself

**1. Is `(3, 2) + (3,)` allowed?**
No: aligned on the right, 2 and 3 differ and neither is 1.

**2. How do you turn a `(3,)` vector into a column?**
`v[:, None]` or `v.reshape(3, 1)`.

## 2
### Multiply: matrices

The caption: *"`(m, k) @ (k, n)` gives `(m, n)`."* The picture adds `broadcast` and `(3, 4)`: `(3, 1) → broadcast → (3, 4)`.

### Element-wise versus matrix multiplication

Two different "multiplications" share the `*` and `@` symbols and get confused constantly:

| Operator | Name | Needs | Meaning |
|---|---|---|---|
| `a * b` | **element-wise** product | Same (or broadcastable) shapes | Multiply position by position |
| `a @ b` | **matrix product** | Inner dimensions agree | Rows of `a` combined with columns of `b` |
| `np.dot(a, b)` | Dot product | Similar to `@` for 1-D and 2-D | Older spelling |

Think of **a restaurant's bill** to see why `@` exists. A table orders `[2 chai, 3 samosa, 1 jalebi]` and the prices are `[15, 20, 30]`. The total is `2×15 + 3×20 + 1×30 = 120`: multiply matching entries, then **add them up**. That "multiply and sum" is the **dot product**. A matrix product does many dot products at once: every row of the left matrix with every column of the right.

### The dot product

```python
orders = np.array([2, 3, 1])
prices = np.array([15, 20, 30])
print(orders @ prices)               # 120      = 2*15 + 3*20 + 1*30
print((orders * prices).sum())       # 120      the same thing spelled out
```

Many totals at once, one per table:

```python
tables = np.array([[2, 3, 1],        # table 1
                   [0, 4, 2],        # table 2
                   [1, 1, 1]])       # table 3     shape (3, 3)
print(tables @ prices)               # [120 140  65]    one bill per table
```

### The shape rule for `@`

For `(m, k) @ (k, n)`:

1. The **inner** dimensions (`k`) must match (they're the lengths of the dot products)
2. The result has the **outer** dimensions: `(m, n)`

```
 A (2, 3)  @  B (3, 2)   =   C (2, 2)
    ↑ ↑          ↑ ↑
    └─┴── 3 = 3 ─┘            result shape = (2, 2) = outer dimensions
```

Each cell `C[i, j]` is the dot product of **row i of A** with **column j of B**:

```python
A = np.arange(6).reshape(2, 3)       # [[0 1 2]
                                     #  [3 4 5]]
B = np.arange(6).reshape(3, 2)       # [[0 1]
                                     #  [2 3]
                                     #  [4 5]]
print(A @ B)
# [[10 13]
#  [28 40]]
```

Check one cell by hand: `C[0, 0]` = row 0 of A `[0, 1, 2]` · column 0 of B `[0, 2, 4]` = `0×0 + 1×2 + 2×4 = 10` ✓. `C[1, 1]` = `[3, 4, 5]` · `[1, 3, 5]` = `3 + 12 + 25 = 40` ✓.

If the inner dimensions disagree you get a clear error:

```python
A @ A       # (2, 3) @ (2, 3): inner 3 vs 2 → ValueError: matmul: Input operand 1 has a mismatch in its core dimension 0 ...
```

Matrix multiplication is **not commutative** (`A @ B` is not `B @ A`; the shapes may not even allow the second), but it **is associative** and distributes over addition.

### Why this matters for AI

A neural-network layer is, at heart, `outputs = inputs @ weights + bias`. An LLM's forward pass is a huge chain of matrix multiplications. A "batch" of 32 inputs, each with 768 numbers, multiplied by a 768×3072 weight matrix is one `(32, 768) @ (768, 3072)` → `(32, 3072)`. GPUs exist largely to do `@` fast. The attention formula in a transformer is `softmax(Q @ Kᵀ / √d) @ V`: two matrix products. Understanding shapes in `@` is a daily skill for working with these models.

### Transpose, `.T`

Transposing swaps rows and columns (shape `(m, n)` → `(n, m)`). It's how you line up the inner dimensions:

```python
Q = np.ones((4, 8))                  # 4 queries, 8 numbers each
K = np.ones((5, 8))                  # 5 keys, 8 numbers each
scores = Q @ K.T                     # (4, 8) @ (8, 5) → (4, 5): every query against every key
print(scores.shape)                  # (4, 5)
```

### Stacks of matrices: batched `@`

For arrays with more than two dimensions, `@` multiplies the **last two** dimensions and broadcasts over the leading ones:

```python
batch = np.ones((10, 4, 8))          # 10 matrices of shape 4×8
w = np.ones((8, 3))
print((batch @ w).shape)             # (10, 4, 3)
```

### Other useful linear algebra

| Function | Use |
|---|---|
| `np.linalg.norm(v)` | Length of a vector: `np.linalg.norm([3, 4])` → `5.0` |
| `np.linalg.inv(A)` | Matrix inverse (square, invertible) |
| `np.linalg.solve(A, b)` | Solve `A x = b` (prefer over inverting) |
| `np.linalg.eig`, `svd` | Eigen-decomposition, singular values (PCA, embeddings compression) |
| `np.outer(a, b)` | Outer product (all pairs): same as `a[:, None] * b[None, :]` |
| `np.einsum("ij,jk->ik", A, B)` | A compact notation for any sum-of-products |
| `np.trace(A)`, `np.diag(A)` | Diagonal sums and values |

```python
v = np.array([3, 4])
print(np.linalg.norm(v))             # 5.0      (3-4-5 triangle)
```

### Performance note

NumPy's `@` calls an optimised library (BLAS) that is much faster than nested Python loops, often by a factor of hundreds. Never write the triple loop for matrix multiplication in Python; and keep array dtypes uniform (`float32` is faster and smaller than `float64` for machine-learning workloads).

### Reading the diagram

Three boxes: `(3, 1)`, `broadcast` and `(3, 4)`. **The middle box is the stretching rule from step 1, which turns the `(3, 1)` input into a `(3, 4)` grid; that grid of every combination is the same kind of shape that a matrix product with the right inner dimension produces.** Say what the result shape of `(3, 5) @ (5, 2)` is, and which dimension disappears.

### What an interviewer will push on

*"What is the difference between `*` and `@` on arrays?"* "`*` multiplies element by element with broadcasting, while `@` is matrix multiplication, taking the dot product of each row of the left operand with each column of the right; for `(m, k) @ (k, n)` the inner dimensions must match and the result is `(m, n)`."

*"Why do neural networks use matrix multiplication?"* "A layer applies the same weights to every input in a batch, which is exactly `inputs @ weights`; expressing it as one matrix product lets optimised BLAS or GPU kernels do all the multiply-and-add work in parallel."

> **New words**
> - **Dot product:** multiply matching entries and sum.
> - **Matrix product (`@`):** every row of A dotted with every column of B.
> - **Inner / outer dimensions:** the matching / resulting sizes in `(m, k) @ (k, n)`.
> - **Transpose (`.T`):** swap rows and columns.
> - **BLAS:** optimised low-level linear algebra routines.
> - **Batched matmul:** multiplying stacks of matrices.
> - **Norm:** the length of a vector.
> - **`einsum`:** a compact notation for tensor sums of products.

### Check yourself

**1. What is the shape of `(4, 8) @ (8, 5)`?**
`(4, 5)`.

**2. Compute the dot product of `[2, 3, 1]` and `[15, 20, 30]`.**
`2×15 + 3×20 + 1×30 = 120`.

## 3
### Similarity: one line

The caption: *"This is the core of vector search."* The picture's last box: `dot product`.

### From words to numbers

An **embedding** model turns a piece of text (a sentence, a document chunk, an image) into a list of numbers, a **vector**, say 768 or 1,536 of them, such that **similar meanings give vectors that point in similar directions**. "How do I reset my password?" and "I forgot my login" land close together; "best biryani in Hyderabad" lands far away. **Vector search** (the heart of RAG, covered in the AI track and the LangChain retrieval lesson) finds the stored vectors nearest to a query vector. With NumPy that is a couple of lines.

### Cosine similarity: the angle between two vectors

How do we measure "pointing the same way"? The **dot product** of two vectors grows when they point in the same direction. Divide by their lengths, and you get the **cosine of the angle** between them:

```
cosine_similarity(a, b) = (a · b) / (‖a‖ × ‖b‖)
```

| Value | Meaning |
|---|---|
| `1.0` | Same direction (very similar) |
| `0.0` | At right angles (unrelated) |
| `-1.0` | Opposite directions |

A tiny two-number example: query `q = [1, 0]` (pointing along the x-axis). Documents: `d0 = [1, 0]` (same direction), `d1 = [0, 1]` (perpendicular), `d2 = [1, 1]` (45° away).

- `q · d0 = 1`; lengths 1 and 1 → cosine 1.0
- `q · d1 = 0` → cosine 0.0
- `q · d2 = 1`; lengths 1 and √2 ≈ 1.414 → 1 ÷ 1.414 = 0.707

```python
q = np.array([1.0, 0.0])
D = np.array([[1.0, 0.0],
              [0.0, 1.0],
              [1.0, 1.0]])                       # three documents, shape (3, 2)

D_unit = D / np.linalg.norm(D, axis=1, keepdims=True)    # make each row length 1
q_unit = q / np.linalg.norm(q)

scores = D_unit @ q_unit
print(scores)                                    # [1.         0.         0.70710678]
print(np.argsort(-scores)[:2])                   # [0 2]    the two best matches, best first
```

That is the whole algorithm: **normalise, one matrix–vector product, sort**. Break it down:

1. `np.linalg.norm(D, axis=1, keepdims=True)` gives a `(3, 1)` column of row lengths: `[[1.], [1.], [1.414]]`
2. `D / that` **broadcasts** the column across each row, dividing every row by its own length: step 1 of this lesson at work
3. `D_unit @ q_unit` is `(3, 2) @ (2,)` → `(3,)`: three dot products at once, one score per document
4. `argsort(-scores)` ranks from the highest score; `[:2]` keeps the top 2 (top-k, from the indexing lesson)

**Pre-normalising** the stored vectors once means each query needs only one cheap dot product per document, and for unit vectors cosine similarity *is* the dot product. That's why many vector databases store normalised embeddings and offer "dot product" as the fast metric.

### Many queries at once

Put the queries in a matrix too: `Q` of shape `(n_queries, dim)` and documents `D` of shape `(n_docs, dim)`:

```python
scores = Q_unit @ D_unit.T          # (n_queries, dim) @ (dim, n_docs) → (n_queries, n_docs)
top3 = np.argsort(-scores, axis=1)[:, :3]      # for each query, the 3 best document indexes
```

One line gives every query's score against every document. With 1,000 queries and 100,000 documents of 768 numbers, that's a `(1000, 768) @ (768, 100000)` product: about 77 billion multiply-adds, which a good CPU or GPU handles in seconds.

### Other distance measures

| Measure | Formula idea | Notes |
|---|---|---|
| **Cosine similarity** | Angle between vectors | Ignores length; the default for text embeddings |
| **Dot product** | `a · b` | Equals cosine for unit vectors; faster; length matters |
| **Euclidean (L2) distance** | `‖a − b‖` | Straight-line distance; smaller means closer |
| **Manhattan (L1) distance** | Sum of absolute differences | Grid-like distance |

Euclidean distance for all pairs also uses broadcasting:

```python
diff = Q[:, None, :] - D[None, :, :]            # (nq, 1, dim) - (1, nd, dim) → (nq, nd, dim)
dist = np.sqrt((diff ** 2).sum(axis=2))          # (nq, nd)
```

This version builds a big `(nq, nd, dim)` intermediate array, so for large data people use the algebraic trick `‖a−b‖² = ‖a‖² + ‖b‖² − 2 a·b` with a matrix product, which avoids it. The lesson: broadcasting is elegant, but know the memory it implies.

### Exact search does not scale forever

Scoring every document (**brute force**, or "flat" search) costs `O(n × d)` per query. For 100,000 documents that's fine; for 100 million it's too slow and too big for memory. Production vector databases use **approximate nearest neighbour (ANN)** indexes (HNSW graphs, IVF clusters, product quantisation) that skip most documents and accept slightly imperfect recall for large speedups. The AI-system-design track's vector-database lessons cover them. Even then, NumPy brute force remains the **ground truth** you compare an ANN index against, and the right tool for a few thousand vectors, a quick prototype or a test.

### A complete mini search

```python
import numpy as np

docs = ["reset your password", "update billing address", "forgot login credentials", "track my order"]
# Pretend embeddings (4 documents, 3 numbers each), as a real model would return:
E = np.array([[0.9, 0.1, 0.0],
              [0.1, 0.9, 0.1],
              [0.8, 0.2, 0.1],
              [0.0, 0.2, 0.9]])
query = np.array([0.85, 0.15, 0.05])             # embedding of "I can't log in"

E_unit = E / np.linalg.norm(E, axis=1, keepdims=True)
q_unit = query / np.linalg.norm(query)
scores = E_unit @ q_unit
for i in np.argsort(-scores)[:2]:
    print(docs[i], round(float(scores[i]), 3))
# reset your password 0.996
# forgot login credentials 0.996
```

The two login-related documents score about 0.996 each (0.9963 and 0.9956 before rounding), the billing document 0.29 and the order-tracking one 0.09, so the right two come first. The point is that the code for meaning-based search is a handful of lines of NumPy.

### Common mistakes

| Mistake | Effect | Fix |
|---|---|---|
| Forgetting to normalise, then using dot product as "cosine" | Longer vectors score higher regardless of meaning | Normalise once, or divide by norms |
| Dividing by a zero-length vector | `nan` or inf | Check norms, add a tiny epsilon |
| Mixing embeddings from **different models** | Meaningless scores | Use the same model for documents and queries |
| Using `argsort(scores)[:k]` (ascending) | Returns the **worst** k | Negate (`-scores`) or reverse |
| Python loops over documents | 100× slower | One matrix product |
| `float64` embeddings for millions of vectors | Double the memory | `float32` |

### The whole answer, in one minute

> "Broadcasting lets NumPy combine arrays of different shapes by aligning them from the right and stretching size-1 dimensions, with no real copies; dimensions must be equal or 1, so a `(3, 1)` column and a `(1, 4)` row give a `(3, 4)` grid, and `keepdims` or `[:, None]` fix mismatched shapes. `@` is matrix multiplication, a batch of dot products where `(m, k) @ (k, n)` gives `(m, n)`, and it underlies neural-network layers and attention. Vector search uses these: normalise each embedding to unit length (a broadcasted division), compute `D_unit @ q_unit` for all cosine similarities in one product, and `argsort(-scores)[:k]` for the top k; for many queries it's `Q @ D.T`. That brute-force approach is exact and fine for thousands of vectors, while large collections use approximate nearest-neighbour indexes."

### Reading the diagram

Four boxes: `(3, 1)`, `broadcast`, `(3, 4)` and `dot product`. **First the shapes are made compatible by broadcasting, then the result feeds the dot product that turns pairs of vectors into single similarity scores, so the final box is the number that ranks the documents.** Say why normalising every vector first makes the dot product equal to cosine similarity.

### What an interviewer will push on

*"How would you implement similarity search with NumPy?"* "Normalise the document embeddings to unit length once, normalise the query, compute `scores = D_unit @ q_unit` for every cosine similarity in a single matrix-vector product, and take `np.argsort(-scores)[:k]` for the top k; for batches of queries use `Q_unit @ D_unit.T`."

*"When would you stop using brute force?"* "When the collection or query rate makes `O(n × d)` per query too slow or the matrix too large for memory, roughly millions of vectors, I'd move to an approximate nearest-neighbour index such as HNSW or IVF, accepting a little recall loss, and still use brute force to measure that recall."

> **New words**
> - **Embedding:** a vector representing the meaning of text or an image.
> - **Cosine similarity:** the cosine of the angle between two vectors.
> - **Unit vector:** a vector of length 1.
> - **Top-k:** the k highest-scoring results.
> - **Brute-force (flat) search:** scoring every item.
> - **ANN (approximate nearest neighbour):** fast, slightly inexact search.
> - **Euclidean distance:** straight-line distance between points.
> - **Recall:** the share of true best matches that were found.

### Check yourself

**1. Why divide each document vector by its own norm?**
So every vector has length 1 and the dot product equals cosine similarity, depending only on direction.

**2. What does `np.argsort(-scores)[:3]` return?**
The positions of the three highest scores, best first.
