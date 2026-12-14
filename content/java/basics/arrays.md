## Arrays

`int[] a = new int[n]` makes `n` zeros; object arrays start as nulls. Length is fixed. `Arrays` offers `sort`, `binarySearch`, `fill`, `copyOf`, `equals`, `hashCode` and `toString`, which you need because arrays themselves compare by identity and print as a type code.

`System.arraycopy` and `Arrays.copyOf` are optimised and clearer than hand-written loops. A two-dimensional array is an array of arrays, so rows can differ in length and may be scattered in memory.

## Why they are fast

Memory is read in cache lines. Walking an array in order gets most elements almost free, and the hardware prefetches what comes next. Walking a two-dimensional array column by column can be many times slower than row by row for the same work.

## Decisions and trade-offs

- **Array or ArrayList?** Use `ArrayList` for most application code: it grows and works with generics. Use arrays for primitives in hot paths, buffers and fixed-size tables.
- **Copy or share?** Defensive copies cost time and memory but keep your invariants. Returning `List.copyOf` is usually clearer than exposing an array.
- **Preallocate** when you know the size; repeated growing copies data.

## How it fails

- `ArrayIndexOutOfBoundsException` from `<=` in a loop condition.
- A getter returns the internal array and a caller sorts it, silently changing your object.
- Allocating an array from an untrusted length field: a single message asking for two billion entries crashes the process. Check the limit first.
- A maximum array size near 2^31 means very large data needs chunking or a different structure.

## In production

Large short-lived arrays create garbage-collection pressure; reuse buffers or stream the data. Set explicit limits on batch and payload sizes, and reject oversize input with a clear error instead of running out of memory.
