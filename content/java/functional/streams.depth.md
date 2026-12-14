## Going deeper

Streams are lazy: nothing runs until a terminal operation, and short-circuiting operations stop early. A stream can be consumed once. Stateful steps such as `sorted` and `distinct` must see everything, so they break laziness and cannot finish on an infinite source. Lambdas should not modify the source or shared state. Streams from files or database cursors hold resources and belong in try-with-resources.

## Harder questions, answered

**Should you use `parallel()`?** Rarely without measuring. It runs on the common pool shared by the whole process, so a blocking task there stalls unrelated work, and small workloads get slower.

**Why is `peek` unreliable?** It may be skipped when the result does not need the elements, for example when `count` can be computed directly.
