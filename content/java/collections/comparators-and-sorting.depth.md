## Going deeper

`Comparator.comparing(Person::last).thenComparing(Person::first)` composes orders, and `nullsFirst` handles gaps. Never write `a - b` as a comparison, since it overflows; use `Integer.compare`. Sorting objects is stable. `PriorityQueue` guarantees only that the head is smallest; iterating it is unordered. `ArrayDeque` is a better stack and queue than `Stack` or `LinkedList`. `BlockingQueue` implementations coordinate producers and consumers and should usually be bounded.

## Harder questions, answered

**What does "Comparison method violates its general contract" mean?** The comparator is inconsistent, often from mishandled ties or values that change during sorting.

**How do you keep the largest k of a stream?** A min-heap of size k: compare with the head and replace it when larger.

## A worked example

```java
record Player(String name, int score, long id) {}

var ranking = Comparator.comparingInt(Player::score).reversed()
        .thenComparing(Player::name)
        .thenComparingLong(Player::id);

players.sort(ranking);
```

Higher scores come first, because `reversed()` applies to what precedes it. Ties go to the name, then to the ID, so the order is total and repeatable. `sort` on a list uses TimSort, which is stable and close to linear on data that is already mostly ordered.

For the top three of a large stream, keep a `PriorityQueue` ordered by the opposite comparator, `ranking.reversed()`, so the weakest of the current winners sits at the head and is evicted when something better arrives.

## Common mistakes

- `(a, b) -> a.score() - b.score()`, which overflows. Use `Integer.compare`.
- A comparator that is inconsistent, for example random or changing during the sort, which can throw “Comparison method violates its general contract”.
- A `TreeSet` whose comparator ignores a distinguishing field: two different objects that compare as zero are treated as duplicates, and one is dropped.
- Sorting an unmodifiable list. Use `stream().sorted().toList()` to get a new one.
- Comparing strings for people with `compareTo`, which orders by code value, so “Z” precedes “a”. Use a `Collator`.

## What interviewers probe

Expect `Comparable` versus `Comparator`: the first is the type's single natural order, the second any order you supply from outside. Be ready for stability, why it matters when sorting by successive keys, and the difference between sorting and selecting. Saying that sorting a million items is O(n log n) while keeping the top k is O(n log k) shows you choose the tool by the question.

## Check yourself

**Why should `compareTo` agree with `equals`?** Sorted sets and maps decide equality with the comparison, not with `equals`. `BigDecimal` is the well-known exception: `1.0` and `1.00` compare as equal but are not `equals`.

## Practice

Write these and test each with ties and an empty list. Sort orders by status in a business order that differs from the enum's declaration, using a small map from status to rank. Sort names with nulls last using `Comparator.nullsLast(Comparator.naturalOrder())`. Find the ten largest of a million random numbers both by sorting and with a heap, and time them.

When you explain a choice, say how much data there is, whether it fits in memory, how often it is sorted and whether the database could do it instead. If a list is read far more often than it changes, keeping it in a `TreeSet` may be better than sorting on each request, provided the comparator includes a unique key. If it changes often and is read rarely, sort at read time.

A last trap worth knowing: changing a field that the comparator uses while the object sits in a sorted set leaves it in the wrong place, where lookups will miss it.

## In one minute

A comparator defines before and after. Chain keys until the order is total, never subtract to compare and sort only what you need.
