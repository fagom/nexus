## The interfaces

`Collection` → `List`, `Set`, `Queue`; `Map` stands apart. Declare variables with the interface (`List<String>`) and choose the implementation where you create it.

| Operation | ArrayList | LinkedList | ArrayDeque |
|---|---|---|---|
| get(i) | O(1) | O(n) | not offered |
| add at end | O(1) amortised | O(1) | O(1) |
| add/remove at front | O(n) | O(1) | O(1) |

`List.of(...)` gives an unmodifiable list. `subList` is a view: changes go through to the original.

## Iteration

For-each uses an `Iterator`. Adding or removing through the list while iterating throws. Use `removeIf`, `Iterator.remove`, or build a new list. `remove(int)` removes by index while `remove(Object)` removes by value, an easy slip with `List<Integer>`.

## Decisions and trade-offs

- Give `new ArrayList<>(expectedSize)` when you know it, to avoid repeated copies.
- Returning an unmodifiable view is cheap; returning a copy is safe even if the source changes later.
- For membership tests on large collections use a set; `list.contains` in a loop is quadratic.

## How it fails

- A query that returns every row into one list works in test and runs out of memory in production.
- A removed element is skipped or an index goes out of range when removing while counting up.
- A small `subList` keeps the whole original list alive.

## In production

Unbounded collections are the most common memory failure. Page database results, cap request arrays, and give in-memory queues a maximum size with a defined policy for what happens when full.
