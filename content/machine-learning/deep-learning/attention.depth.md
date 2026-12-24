## Decisions and trade-offs

- **Full attention** compares every token with every other, so cost grows with the square of length; sparse or windowed forms save it and may miss distant links.
- **More heads** look at more relationships for more parameters.
- **Fused implementations** (such as FlashAttention-style kernels) use memory far better at identical results.

## How it fails

Memory runs out on long inputs. A wrong mask lets the model see future tokens in training and it looks brilliant until deployed. Padding not masked out changes results by batch.

## In production

Serving cost is dominated by attention and its cache, so limit input length, cache shared prefixes and batch requests of similar length. Test that outputs for one input do not depend on what else is in the batch.
