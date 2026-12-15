## Going deeper

Streams are lazy: nothing runs until a terminal operation, and short-circuiting operations stop early. A stream can be consumed once. Stateful steps such as `sorted` and `distinct` must see everything, so they break laziness and cannot finish on an infinite source. Lambdas should not modify the source or shared state. Streams from files or database cursors hold resources and belong in try-with-resources.

## Harder questions, answered

**Should you use `parallel()`?** Rarely without measuring. It runs on the common pool shared by the whole process, so a blocking task there stalls unrelated work, and small workloads get slower.

**Why is `peek` unreliable?** It may be skipped when the result does not need the elements, for example when `count` can be computed directly.

## A worked example

The three most active users from a list of events:

```java
List<String> top = events.stream()
        .collect(groupingBy(Event::user, counting()))
        .entrySet().stream()
        .sorted(Map.Entry.<String, Long>comparingByValue().reversed()
                .thenComparing(Map.Entry.comparingByKey()))
        .limit(3)
        .map(Map.Entry::getKey)
        .toList();
```

The first pipeline counts per user; the second ranks the counts. The key is a tie-breaker so the result is stable between runs. `toList` returns an unmodifiable list.

`flatMap` flattens one level: `orders.stream().flatMap(o -> o.lines().stream())` gives every line of every order as one stream.

## Common mistakes

- Reusing a stream, which throws `IllegalStateException`.
- Forgetting the terminal operation, so nothing happens at all.
- Using `peek` for real work; it may be skipped when not needed.
- An infinite `Stream.iterate` without `limit`.
- Sorting before filtering, which sorts items you will throw away.
- Not closing streams that hold resources, such as `Files.lines`.

## What interviewers probe

Intermediate versus terminal operations and laziness come first. Then `map` versus `flatMap`, and which operations are stateful: `sorted` and `distinct` must see everything before they can emit, which costs memory and defeats early exit. You may be asked to write a grouping from memory, so practise `groupingBy` with a downstream collector. Say when you would choose a loop, since that judgement is what is really being tested.

## Check yourself

**How much work does `filter(x).map(y).findFirst()` do?** Only as much as needed to find one match. Each element passes through both stages before the next is taken.

## Practice

Using a list of employees with department and salary, write: names sorted by salary, the highest paid in each department, the average salary per department, whether any department has no one above a threshold, and the second highest distinct salary. The last needs `map`, `distinct`, `sorted` with reverse order, `skip(1)` and `findFirst`, and returns an `Optional` that is empty when there is only one value.

Then predict what a pipeline prints when `peek` is placed before and after `filter` with `findFirst` at the end. Running it shows that elements travel one at a time, and that nothing after the first match is examined.

Finally, rewrite one of your pipelines as a loop and compare. Choose whichever a colleague would understand faster, and be able to defend that choice.

## In one minute

A pipeline has a source, lazy intermediate stages and one terminal operation that pulls elements through one at a time. `map` transforms, `flatMap` flattens, `filter` selects and collectors aggregate. Sorting and distinct need to see everything. A stream is used once and does not change its source.

Reach for a loop when you need indexes, several pieces of running state or an early exit with side effects. The measure is how quickly the next reader understands it, not how few lines it takes. Name complex conditions as methods so the pipeline still reads as a sentence.

Practise both forms until the choice is easy.
