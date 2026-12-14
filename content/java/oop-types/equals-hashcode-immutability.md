## The contract

`equals` must be reflexive, symmetric, transitive, consistent and false for null. Equal objects must return the same `hashCode`. Unequal objects should usually return different codes, but need not. `Objects.equals` and `Objects.hash` handle the boilerplate; records generate both.

Identity (`==`) is the right equality for entities with a lifecycle, until you have a stable identifier to compare instead.

## Immutability

Make fields `final`, copy mutable inputs and outputs, and offer methods that return a new object (`plus`, `withName`). The Java memory model guarantees that final fields set in the constructor are visible to every thread that sees the object, so immutable values can be shared without synchronisation.

## Decisions and trade-offs

- **Which fields define equality?** For values, all of them. For database entities, a business key or id; including mutable fields breaks sets.
- **Copy cost:** copying a large list on every change is wasteful. Persistent collections or a builder can help.
- **`instanceof` or `getClass()` in equals?** With subclasses either choice has problems; making value classes final avoids the question.

## How it fails

- A poor hash (a constant, or few distinct values) turns a hash map into a list and latency climbs with size.
- JPA entities hashing a generated id change hash when saved.
- `BigDecimal("1.0").equals(new BigDecimal("1.00"))` is false; use `compareTo`.

## In production

Cache keys are the usual place this bites: a key that omits the tenant or locale serves one customer's data to another. Include everything that changes the answer in the key, and test equality explicitly for key classes.
