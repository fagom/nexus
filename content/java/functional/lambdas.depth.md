## Going deeper

A lambda implements an interface with one abstract method: `Function`, `Predicate`, `Supplier`, `Consumer` and their primitive variants, which avoid boxing. It may capture only effectively final locals. `this` inside a lambda is the enclosing object, unlike in an anonymous class, so a lambda registered somewhere long-lived keeps that object alive. Method references such as `String::trim` are shorter and also capture a receiver if written `this::handle`.

## Harder questions, answered

**How do lambdas handle checked exceptions?** The standard interfaces declare none, so wrap in an unchecked exception such as `UncheckedIOException`, or define your own interface.

**Are lambdas expensive?** They are created through `invokedynamic`; non-capturing ones are typically reused, and capturing ones may allocate, which the JIT can often remove.

## A worked example

```java
Predicate<Order> paid = o -> o.status() == Status.PAID;
Predicate<Order> large = o -> o.cents() > 100_000;
Function<Order, String> label = o -> o.id() + " " + o.city();

orders.stream()
      .filter(paid.and(large.negate()))
      .map(label)
      .forEach(System.out::println);
```

Small named conditions can be combined and tested on their own. `System.out::println` is a method reference, a shorter form of `s -> System.out.println(s)`. `Order::cents` works where a function of an order is expected, the order becoming the receiver.

A retry helper takes the work as a `Supplier<T>`, calls it, catches a transient failure and calls it again. Because nothing ran when the supplier was created, each attempt really is a new attempt.

## Common mistakes

- Trying to change a captured local variable. Use the stream's result, not a counter.
- Working around that with a one-element array, which compiles and is not thread-safe.
- Long multi-line lambdas that would read better as a named method.
- Throwing checked exceptions, which the standard interfaces do not allow.
- Using `Function<Integer, Integer>` in a hot loop and paying for boxing.

## What interviewers probe

Expect: what is a functional interface (exactly one abstract method), what may be captured and why, and how lambdas differ from anonymous classes. A lambda introduces no new scope for `this` and is compiled using `invokedynamic`, not a class file per lambda. A design question may ask you to replace a strategy hierarchy with functions, and to say when you would keep named classes, for example when the strategy has state or several operations.

## Check yourself

**Why must captured locals be effectively final?** The lambda copies the value and may run later or on another thread, after the method has returned. Allowing changes would create two versions of one variable.

## Practice

Replace an `if` chain that selects a discount rule with a `Map<String, Function<Order, Long>>`, then discuss what was lost: the compiler no longer checks that every case is covered, which an enum with a method per constant would keep.

Write `memoize(Function<K, V>)` using `ConcurrentHashMap.computeIfAbsent`, and say why it fails for recursive functions that call the same map. Write a `retry(Supplier<T>, int)` helper and test it with a supplier that fails twice.

In review, prefer a method reference when it reads as a sentence and a short lambda otherwise. A lambda longer than three or four lines usually deserves a name, which also gives it a place to be tested. Checked exceptions are the awkward case: wrap them at the boundary into an unchecked type that keeps the cause, not with a generic trick that hides them.

## In one minute

A lambda implements the single method of a functional interface. It captures effectively final values, takes its type from the context and lets you pass behaviour, delay work or compose conditions. Prefer the standard interfaces.
