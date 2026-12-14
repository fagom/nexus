## Going deeper

`Comparator.comparing(Person::last).thenComparing(Person::first)` composes orders, and `nullsFirst` handles gaps. Never write `a - b` as a comparison, since it overflows; use `Integer.compare`. Sorting objects is stable. `PriorityQueue` guarantees only that the head is smallest; iterating it is unordered. `ArrayDeque` is a better stack and queue than `Stack` or `LinkedList`. `BlockingQueue` implementations coordinate producers and consumers and should usually be bounded.

## Harder questions, answered

**What does "Comparison method violates its general contract" mean?** The comparator is inconsistent, often from mishandled ties or values that change during sorting.

**How do you keep the largest k of a stream?** A min-heap of size k: compare with the head and replace it when larger.
