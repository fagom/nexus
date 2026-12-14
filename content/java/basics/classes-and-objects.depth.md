## Going deeper

Field initialisers and constructors run top of the hierarchy first, so calling an overridable method from a constructor runs subclass code before the subclass's fields are set. `final` fields make an object easier to reason about and safe to publish to other threads, though a final reference to a list still permits changing the list; copy with `List.copyOf` to defend. Static state is shared by the whole process and makes tests depend on order. Objects are reclaimed when unreachable, so cleanup belongs in `close`, not in finalisers, which are deprecated.

## Harder questions, answered

**How do you make a class immutable?** Final class or private constructor, final private fields, no setters, and defensive copies of mutable inputs and outputs.

**Constructor or static factory?** A factory can have a descriptive name, return a cached instance or a subtype.
