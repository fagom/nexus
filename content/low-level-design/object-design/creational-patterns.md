## The problem they solve

Construction is a decision. Whoever writes `new PostgresStore(url)` has chosen the database, and every place that writes it must be edited when the choice changes. Creational patterns gather those choices so that the rest of the code only uses objects.

## Factory

A factory is any function that returns something satisfying an interface.

```python
def gateway_for(method: str) -> Gateway:
    return {"card": CardGateway, "bank": BankGateway}[method]()
```

A dictionary is a perfectly good factory. It beats a chain of conditionals because registration can be open: a plugin adds its entry without editing the function. Reach for a factory when the concrete type depends on run-time data, or when construction needs steps that callers should not repeat.

The **factory method** form lets a subclass decide what to build. The **abstract factory** builds a family of related objects that must match, such as a connection, a query builder and a migrator for one database. It is useful and rare; do not introduce it for a single product.

## Builder

Some objects have many optional parts and rules about their combination: an HTTP request, a query, a test fixture. A long positional constructor invites swapped arguments, and half-configured mutable objects leak into the program.

A builder collects the parts and then produces a finished, immutable object in one `build()` call, which is the single place to validate. Java uses it heavily. Python has keyword arguments, defaults and dataclasses, so a separate builder is usually unnecessary. Go prefers an options struct, or functional options when defaults are subtle:

```go
func NewServer(addr string, opts ...Option) *Server
```

## Singleton

A singleton guarantees one instance and gives global access to it. The first half is often a real need (one connection pool per process). The second half is the problem: any code can reach it, so dependencies disappear from signatures, tests share state, and the order of initialisation becomes fragile.

If you must build one lazily under concurrency, use the language's guarantee rather than your own locking:

- **Python**: a module is imported once, so a module-level object is already a singleton; `functools.cache` on a factory function also works.
- **Go**: `sync.Once` or `sync.OnceValue`.
- **Java**: a static holder class, or a single-element enum.

The hand-written double-checked lock is a classic interview trap. Without `volatile` in Java, another thread can see a reference to an object whose fields are not yet written.

## Dependency injection

The quiet alternative to most creational patterns is to build the object graph in one place, usually `main`, and pass collaborators in. You keep exactly one pool, tests pass a fake, and reading a constructor tells you what a class needs. Frameworks automate the wiring for large Java services; in small programs plain code is clearer.

## Prototype and pooling

Two related ideas come up occasionally. A **prototype** creates new objects by copying a configured one, useful when construction is expensive or the type is only known at run time; watch out for shallow copies sharing mutable fields. An **object pool** reuses expensive objects such as connections and buffers. A pool is worth it when creation costs real time (a TLS handshake) and harmful when it merely fights the garbage collector. Pools need limits, timeouts and a health check, or they become the outage.

## Choosing

Start with a constructor. Add a factory when the choice depends on data, a builder when construction has rules, a pool when creation is measurably expensive, and pass everything shared in from the top. If a pattern does not remove a concrete problem you can describe in one sentence, leave it out.
