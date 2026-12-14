## Records

A record is a class whose purpose is its data. Components become private final fields with accessors such as `money.cents()`. Equality is by value. A compact constructor runs before assignment:

```java
record Range(int low, int high) {
    Range {
        if (low > high) throw new IllegalArgumentException("low > high");
    }
}
```

Records can implement interfaces and declare methods, but cannot extend classes or add instance fields.

## Enums

An enum is a class with a fixed set of instances. Each constant can carry data (`EUR("€", 2)`) and methods, and `switch` over it can be checked for completeness. `valueOf` turns a name into a constant and throws for unknown names.

## Decisions and trade-offs

- **Record or class?** A record exposes its components: good for messages, keys and results; wrong when you want to hide representation or mutate state.
- **Enum or database table?** An enum for sets that change with a release; data for sets that operators change at run time.
- **Records as map keys** work well because `equals` and `hashCode` are generated, provided the components are immutable.

## How it fails

- A record holding the caller's list changes when the caller changes the list.
- Storing `ordinal()` and later inserting a constant shifts every stored value.
- Deserialising a new constant sent by a newer service throws in the older one.

## In production

For anything that crosses a service boundary, plan for unknown values: map them to an explicit `UNKNOWN` and count them. Add enum constants in two releases: first teach readers to accept the new value, then start writing it. Store enum names or your own stable codes. Arrays in records compare by identity, so prefer lists.
