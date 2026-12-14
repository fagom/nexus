### What this is about
**Collectors** turn a stream into a map. The default `toMap` crashes on a duplicate key, and writing to a shared list from a parallel stream corrupts it.

### What you need to know
- `Collectors.toMap(key, value, merge)`: the third argument decides duplicates.
- `BinaryOperator.maxBy(comparator)` keeps the larger.
- `groupingBy(key, TreeMap::new, counting())` gives sorted keys.
- Let the stream collect; don't mutate shared state.

### What you'll do
Run the first cell to see an unsafe parallel write. Then do the task.

## Task 1
In class `Index`:
- `static Map<String, Event> latest(List<Event> events)`: each user's event with the largest `at`
- `static Map<String, Long> counts(List<Event> events)`: event type → number, with types in alphabetical order
