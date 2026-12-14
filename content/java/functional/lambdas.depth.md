## Going deeper

A lambda implements an interface with one abstract method: `Function`, `Predicate`, `Supplier`, `Consumer` and their primitive variants, which avoid boxing. It may capture only effectively final locals. `this` inside a lambda is the enclosing object, unlike in an anonymous class, so a lambda registered somewhere long-lived keeps that object alive. Method references such as `String::trim` are shorter and also capture a receiver if written `this::handle`.

## Harder questions, answered

**How do lambdas handle checked exceptions?** The standard interfaces declare none, so wrap in an unchecked exception such as `UncheckedIOException`, or define your own interface.

**Are lambdas expensive?** They are created through `invokedynamic`; non-capturing ones are typically reused, and capturing ones may allocate, which the JIT can often remove.
