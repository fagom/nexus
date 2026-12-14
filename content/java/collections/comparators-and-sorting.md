## Ordering

`Comparable.compareTo` defines natural order. `Comparator.comparing(Order::total).reversed().thenComparing(Order::id)` builds others. Handle missing values with `Comparator.nullsLast`.

`List.sort` uses TimSort: stable, O(n log n), and fast on partly ordered data. Primitive arrays use a quicksort variant, where stability is meaningless.

## Decisions and trade-offs

- **Where to sort:** a database with a suitable index returns ordered pages without loading everything. Sorting in the application needs all rows in memory.
- **Total order:** add a unique tie-breaker, or equal keys may appear in different positions between requests, and pagination skips or repeats rows.
- **Precompute keys** when the comparison is expensive (normalised names, parsed dates).

## How it fails

- `a.age - b.age` overflows.
- An inconsistent comparator throws "Comparison method violates its general contract!", usually only on large inputs.
- Comparing text by code point orders `Z` before `a`; use a `Collator` for human-facing order.
- Offset pagination over changing data shows duplicates.

## In production

Use keyset pagination (`WHERE (created, id) < (?, ?) ORDER BY created DESC, id DESC`) for large, live lists. Cap page sizes. Never let a client choose an arbitrary sort column without an index behind it: one request can scan the whole table.
