## Going deeper

The contract: `equals` is reflexive, symmetric, transitive and consistent, and equal objects have equal hash codes. Base both on the same fields. `getClass` comparison forbids subclasses from being equal to parents; `instanceof` allows it and can break symmetry if a subclass adds state. An object whose hash changes while stored in a `HashMap` cannot be found again. `Comparable` should agree with `equals`, or a `TreeSet` and a `HashSet` will disagree about duplicates, as `BigDecimal` does.

## Harder questions, answered

**What is wrong with a hash code that always returns 1?** It is legal and turns the map into a single bucket, with slow lookups.

**How should JPA entities implement equality?** Carefully: a generated id is null before saving, so use a stable business key or a constant hash with id comparison.

## A worked example

```java
public final class ProductCode {
    private final String region;
    private final int number;

    @Override public boolean equals(Object o) {
        return o instanceof ProductCode p && number == p.number && region.equals(p.region);
    }
    @Override public int hashCode() { return Objects.hash(region, number); }
}
```

Both methods use the same two fields, which is what keeps the contract. The `instanceof` pattern also returns false for `null`. In new code, `record ProductCode(String region, int number)` gives exactly this behaviour in one line.

An immutable class with a collection needs a defensive copy: `this.tags = List.copyOf(tags);`. Without it the caller keeps a reference to the original list and can change the object after construction.

## Common mistakes

- Writing `equals(ProductCode other)`. That overloads rather than overrides, and collections never call it. `@Override` catches this.
- Including a database ID that is assigned after the object is already in a set.
- Using `getClass` in one class and `instanceof` in another, which breaks symmetry between parent and child.
- Comparing arrays inside `equals` with `==`.

## What interviewers probe

You are likely to be asked for the contract: reflexive, symmetric, transitive, consistent, and false for null. Then what happens when `hashCode` is missing: two equal objects land in different buckets and the set keeps both. A deeper question is why immutability helps concurrency. An object that never changes can be shared between threads with no locks, provided its fields are final and it does not leak during construction.

## Check yourself

**Two objects have the same hash code. Are they equal?** Not necessarily. There are only about four billion hash codes and far more possible objects, so collisions are normal. The guarantee runs one way: equal objects share a hash code.

**Does `final` make a list immutable?** No. It stops the variable being pointed at a different list; the list itself can still be changed. Use `List.copyOf`, which returns an unmodifiable copy and rejects null elements. The elements themselves may still be mutable, so ask how deep the immutability needs to go.

**How would you test the contract?** Build two equal instances from separate inputs, assert both directions of `equals`, assert matching hash codes, and check that a set containing one reports that it contains the other.

## Before you move on

Write a test that adds an object to a `HashSet`, mutates it and calls `contains`.

## In one minute

Equal objects need equal hashes, both from unchanging fields.
