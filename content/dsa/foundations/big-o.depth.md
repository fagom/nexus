## Real costs and memory

Big-O drops constants that matter in practice. A linear scan of a small array often beats a hash lookup because memory is read in cache lines and the processor predicts the next one. Following pointers costs far more than reading neighbouring elements. Amortised cost hides occasional slow operations, which show up in latency percentiles.

## Where it is used

Deciding whether a query, a loop in a request handler or a batch job will survive ten times the data. Accidental quadratic work, such as a lookup inside a loop, is among the commonest production performance bugs. Some inputs are chosen by attackers to reach the worst case.
