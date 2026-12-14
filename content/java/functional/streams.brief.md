### What this is about
A **stream** describes a pipeline that runs only when a result is asked for. Grouping and ranking with it is everyday Java.

### What you need to know
- `filter`, `map`, `sorted`, `limit` are lazy; `toList`, `count`, `findFirst` run the pipeline.
- `Collectors.groupingBy(key, Collectors.summingLong(value))`.
- Sort map entries with `Map.Entry.comparingByValue(Comparator.reverseOrder()).thenComparing(...)`.
- Use `long` for money.

### What you'll do
Run the first cell and see which elements are looked at. Then do the task.

## Task 1
Write `static List<String> top(List<Order> orders, int n)` in `Report`.
1. Keep orders with status `"PAID"`.
2. Total `cents` per customer.
3. **Return** the names of the `n` largest totals, highest first, ties by name.
