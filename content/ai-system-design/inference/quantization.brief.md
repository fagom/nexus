### What this is about
**Quantisation** stores model weights as 8-bit integers instead of 32-bit floats: a quarter of the memory, at a small cost in precision. A single unusually large value can spoil it, and you see why.

### What you need to know
- **Symmetric int8**: choose a `scale`, store `q = round(x / scale)` from -127 to 127, recover `x ≈ q × scale`.
- Normally `scale = largest absolute value / 127`.
- One **outlier** makes the scale large, so ordinary values round to almost nothing.
- Fixes: a separate scale **per row**, or a **percentile** scale with clipping.

### What you'll do
Run the first cell: a 256×256 weight matrix with one outlier. Then do both tasks.

## Task 1
Write `quantize(W, axis=None)` returning `(q, scale)`, with `q` of type `np.int8`.
- `axis=None`: one scale for the whole matrix.
- `axis=1`: one scale per row, shaped `(rows, 1)` (use `keepdims=True`).

**Check expects** per-row scales to give much lower error on the other rows than a single scale.

## Task 2
Write `quantise(x, percentile=99.0)`: take the scale from that percentile of `abs(x)` instead of the maximum, and clip values beyond it to ±127.

**Return** `(q, scale)`. If the input is all zeros, return zeros and a scale of 1.0.
