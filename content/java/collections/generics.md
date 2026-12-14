## Type parameters

A generic class or method declares parameters (`class Box<T>`, `<K, V> V lookup(...)`). The compiler checks every use and inserts casts. Bounds restrict what a parameter can be and therefore what you may call on it.

## Wildcards

`List<? extends Number>` is a list of some subtype of Number: you can read Numbers but not add. `List<? super Integer>` can accept Integers. The rule: a parameter that **produces** values uses `extends`, one that **consumes** them uses `super`.

## Erasure

At run time `List<String>` and `List<Integer>` are both `List`. So there are no generic arrays, no `T.class`, and no overloading that differs only in type arguments. Libraries that need the type, such as JSON mappers, take a `Class<T>` or a type token.

## Decisions and trade-offs

- Wildcards in parameters make an API flexible; wildcards in return types make callers suffer.
- Raw types switch checking off. Treat the warnings as errors.
- Heavily nested generics are a sign a named type (a record) would read better.

## How it fails

- A raw or unchecked cast puts the wrong type into a collection; the `ClassCastException` appears later, far from the cause.
- Deserialising into `List<Order>` without type information yields a list of maps that fails on first use.
- Boxing through `Map<Integer, Long>` in a hot path allocates heavily.

## In production

Design library signatures for the caller: accept the widest useful type (`Collection<? extends Event>`) and return a specific one. Enable `-Xlint:unchecked` and fail the build on new warnings, since each one is a potential run-time cast failure.
