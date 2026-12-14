## 1
An embedding model places “reset my password” near “cannot sign in”. Finding the nearest vectors then finds passages by meaning. It can also miss exact identifiers, which is why keyword search is often added.

## 2
A hundred million vectors of 768 numbers means 77 billion multiplications per query. Approximate indexes accept missing a few neighbours to be thousands of times faster. You choose how much recall to trade for speed.

## 3
Upper layers make long jumps, lower ones refine. Visiting more nodes raises recall and latency, a setting to tune against exact search.

## 4
Compression can shrink vectors tenfold or more. Errors from it are corrected by rescoring the top few hundred with originals. This lets a single machine hold many more vectors. Measure recall after compressing, since some data compresses poorly.

## 5
If only 1% of documents are allowed, ten nearest results may all be forbidden. Filter inside the search or partition by tenant. Test recall with filters applied, not only without them.
