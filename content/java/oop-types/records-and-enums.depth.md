## Going deeper

A record's components are final, and `equals`, `hashCode` and `toString` use all of them. A compact constructor validates and normalises. Arrays inside a record compare by identity, so prefer lists and copy them. `toString` prints every component, including secrets, unless overridden. Enums are full classes with fields and methods, are safe singletons and work well in `EnumMap` and `EnumSet`, which are compact and fast. Never persist `ordinal()`: reordering constants silently changes stored meaning.

## Harder questions, answered

**What happens when an old service reads a new enum value from a message?** Parsing fails unless you plan for it, for instance with an explicit unknown constant. This matters in rolling deploys.

**When is a record the wrong choice?** For an entity with identity and changing state, such as a JPA entity.
