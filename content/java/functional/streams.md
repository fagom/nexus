## Pipelines

A stream has a source (`list.stream()`, `IntStream.range`, `Files.lines`), intermediate operations (`filter`, `map`, `flatMap`, `distinct`, `sorted`, `limit`) and one terminal operation (`toList`, `count`, `findFirst`, `reduce`, `collect`).

Primitive streams (`IntStream`, `LongStream`) avoid boxing and offer `sum` and `summaryStatistics`.

`sorted` and `distinct` must see everything, so they break the one-element-at-a-time flow and need memory for the whole input.

## Decisions and trade-offs

- **Stream or loop?** Streams suit transformations and aggregation. Use a loop for checked exceptions, several accumulators or complex early exit.
- **`toList()` or `Collectors.toList()`?** `toList()` returns an unmodifiable list.
- **Stream from I/O** (`Files.lines`) holds a resource and must be closed with try-with-resources.

## How it fails

- Reusing a stream throws `IllegalStateException`.
- `peek` used for work may not run if the terminal operation can answer without it, as `count` can.
- Infinite streams without `limit` never end.
- A query result streamed outside its transaction fails when the connection is gone.

## In production

Streaming a large file or result set keeps memory flat only if every stage is streaming and the source is too: a database driver may still load all rows unless a fetch size is set. Name complex stages as methods so profiles and stack traces stay readable.
