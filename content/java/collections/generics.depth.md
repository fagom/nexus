## Going deeper

Generics are erased: at run time a `List<String>` and a `List<Integer>` are the same class, so you cannot test for the type argument, create `new T[]` or overload on it. `List<Integer>` is not a `List<Number>`, or a `Double` could be added. Wildcards express variance: `? extends T` for reading producers, `? super T` for consumers (PECS). Raw types switch checking off and move errors to distant casts.

## Harder questions, answered

**How do libraries read generic types for JSON?** From signatures kept on classes and fields, captured with an anonymous subclass, the "type token" idiom.

**What is heap pollution?** A collection holding an element of the wrong type through unchecked casts or generic varargs, failing later where the element is read.

## A worked example

```java
static <T extends Comparable<? super T>> T max(Collection<? extends T> items) {
    var it = items.iterator();
    T best = it.next();
    while (it.hasNext()) {
        T next = it.next();
        if (next.compareTo(best) > 0) best = next;
    }
    return best;
}

static void fill(List<? super Integer> out) { out.add(1); out.add(2); }
```

`max` only reads from the collection, so it accepts any subtype of T. `fill` only writes, so it accepts a list of `Integer`, `Number` or `Object`. An empty collection makes `it.next()` throw `NoSuchElementException`, which is a reasonable contract but worth documenting.

## Common mistakes

- Expecting `List<Integer>` to be a `List<Number>`. It is not: if it were, you could add a `Double` to a list of integers. Arrays do allow this and fail at run time with `ArrayStoreException`.
- Using raw types such as `List`, which turns checking off.
- Adding to a `List<? extends Number>`. The compiler cannot know which subtype it holds.
- Suppressing unchecked warnings across a whole class instead of the one safe line.

## What interviewers probe

The two favourites are erasure and wildcards. For erasure, say what it prevents and why it was chosen: old and new code had to run together on the same JVM. For wildcards, give the producer and consumer rule with an example such as `Collections.copy`. A stronger candidate adds that generics do not work with primitives, so `List<int>` is impossible and boxing costs memory.

## Check yourself

**How can a method know the class of T at run time?** It cannot from T itself. Pass a `Class<T>` argument, or a factory such as `Supplier<T>`, and use that to create instances or check types.

## Practice

Write a `Pair<A, B>` record and a method that swaps it, returning `Pair<B, A>`. Write a generic bounded stack over an array and notice that you must create an `Object[]` and cast, because `new T[n]` is not allowed. Write `copy(List<? super T> to, List<? extends T> from)` and check which calls compile.

Read the error messages the compiler gives when you get a wildcard wrong. They are verbose, and learning to find the two types that do not match is a practical skill.

In design discussions, resist making everything generic. A type parameter is justified when the same code must work on several types and keep their identity for the caller. One used only once in a signature can usually be a wildcard, and one that only ever takes a single type should be that type. Readers pay for each extra parameter.
