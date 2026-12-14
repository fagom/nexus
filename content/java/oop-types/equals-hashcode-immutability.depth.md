## Going deeper

The contract: `equals` is reflexive, symmetric, transitive and consistent, and equal objects have equal hash codes. Base both on the same fields. `getClass` comparison forbids subclasses from being equal to parents; `instanceof` allows it and can break symmetry if a subclass adds state. An object whose hash changes while stored in a `HashMap` cannot be found again. `Comparable` should agree with `equals`, or a `TreeSet` and a `HashSet` will disagree about duplicates, as `BigDecimal` does.

## Harder questions, answered

**What is wrong with a hash code that always returns 1?** It is legal and turns the map into a single bucket, with slow lookups.

**How should JPA entities implement equality?** Carefully: a generated id is null before saving, so use a stable business key or a constant hash with id comparison.
