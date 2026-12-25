---
title: Handing over a slip with instructions
level: intermediate
minutes: 10
summary: "\"Sort these files.\" By what? You hand over a slip with the rule on it: by date. A lambda is such a slip: a small piece of behaviour that you pass on like a value."
outcomes:
  - Read and write lambdas and method references
  - Know the most important functional interfaces
  - Understand why captured variables mustn't change
  - Handle exceptions in lambdas
key_points:
  - A lambda is an object of an interface with exactly one abstract method.
  - Function, Predicate, Consumer, Supplier. More you rarely need.
  - Captured local variables must be effectively final.
  - Longer than three lines? Give it a name, as a method.
references:
  - {kind: docs, title: "Lambda Expressions", url: "https://dev.java/learn/lambdas/", source: dev.java, minutes: 25, why: "From the first lambda to combining them, very well built up."}
  - {kind: docs, title: "Comparator", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/Comparator.html", source: Oracle, minutes: 6, why: "The best example in the JDK of an interface built around lambdas."}
  - {kind: docs, title: "Package java.util.stream", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/stream/package-summary.html", source: Oracle, minutes: 12, why: "Where you'll use lambdas most. Read the part on side effects."}
interview:
  - q: Why must local variables in a lambda be effectively final?
    level: intermediate
    a: "The lambda can outlive the method and run in another thread. Local variables live on the stack of the method, so the lambda gets a copy of the value. If one of them were allowed to change afterwards, the two would drift apart, so the language forbids it. Fields can change, there it's a reference to this that's captured, and then I have to think about threads myself."
  - q: What's a functional interface?
    level: beginner
    a: "An interface with exactly one abstract method. A lambda provides the body for it. Default and static methods don't count. The annotation @FunctionalInterface lets the compiler check it. In java.util.function there are the common ones, for example Function, Predicate, Supplier and Consumer, plus variants for primitives so that nothing's boxed."
---
You ask an assistant: "Sort these files." They ask back: "**By what?**" You hand over a slip: *by date, newest first*.

The assistant knows how to sort. What's missing is the **rule**. It's on the slip, and tomorrow you hand over a different one.

In code, that slip used to be a whole class. Now it's this:

```java
var files = new ArrayList<>(List.of("tax-2024", "bill", "photo-old"));
files.sort((a, b) -> Integer.compare(a.length(), b.length()));
files                                        // [bill, tax-2024, photo-old]
```

`(a, b)` are the inputs, after the arrow comes the result. The types aren't there, the compiler knows them from the list.

:::slides
title: What becomes of the long form
nodes:
  a: doc 0,1.4 Class | 5 lines
  b: note 4.6,1.4 Lambda | 1 line
  c: note 9.2,1.4 Method reference
frames:
  - title: "Before 2014"
    text: "`new Comparator<String>() { public int compare(String a, String b) { return … } }`. Four lines of packaging around one line of content."
    hot: [a]
  - title: "Lambda"
    text: "`(a, b) -> Integer.compare(a.length(), b.length())`. The interface has only **one** abstract method, so it's clear which one is meant."
    links: ["a ~> b"]
    hot: [b]
  - title: "Method reference"
    text: "`Comparator.comparingInt(String::length)`. If the lambda only calls an existing method, name that one."
    links: ["a -> b", "b ~> c"]
    hot: [c]
:::

## Four slips that you need all the time

```java
import java.util.function.*;
Function<String, Integer> length = String::length;          // one in, one out
Predicate<String> isLong = s -> s.length() > 5;             // a yes/no question
Supplier<List<String>> fresh = ArrayList::new;              // nothing in, one out
Consumer<String> print = s -> System.out.println("> " + s); // one in, nothing out

length.apply("samosa")                       // 6
isLong.negate().test("chai")                 // true
print.accept("done")                         // > done
```

:::cards
title: How to remember them
items:
  - {front: "`Function<A, B>`", back: "Turns A into B. For `map`."}
  - {front: "`Predicate<A>`", back: "Yes or no. For `filter`, `removeIf`."}
  - {front: "`Supplier<A>`", back: "Delivers when asked. For \"only calculate if needed\"."}
  - {front: "`Consumer<A>`", back: "Swallows it. For `forEach`."}
  - {front: "`UnaryOperator<A>`, `BinaryOperator<A>`", back: "The same type in and out, with one or two inputs. For `reduce`, `merge`."}
:::

## Writing methods that take slips

```java
<T> T timed(String name, Supplier<T> work) {
    long start = System.nanoTime();
    try { return work.get(); }
    finally { System.out.println(name + " finished"); }     // here: record the time
}
timed("sum", () -> 2 + 3)                    // sum finished → 5
```

Before and after are fixed, the middle is brought by the caller. Transactions, retries, locks: they all look like this.

A `Supplier` is also good for **laziness**: `log.debug(() -> "Cart: " + expensive())` only builds the text if debug is switched on.

:::quiz
questions:
  - q: "`int n = 0; list.forEach(x -> n++);` doesn't compile. Why?"
    options: ["forEach can't count", "n is an int", "A semicolon's missing", "n is captured, and captured local variables mustn't change"]
    answer: 4
    why: "And that's a good thing: with several threads it would count wrongly. Use `list.size()` or `stream().filter(…).count()`."
  - q: "What's `Order::total`?"
    options: ["A call of total", "A static field", "A slip: \"give me an order, I'll return its total\". Nothing's called yet", "The sum of all orders"]
    answer: 3
    why: "It's equal to `o -> o.total()`. It only runs when somebody applies it."
:::

## What the slip remembers

```java
Predicate<String> longerThan(int n) { return s -> s.length() > n; }
var p3 = longerThan(3);
p3.test("chai")                              // true
```

The method `longerThan` has long finished, but the lambda still knows `n = 3`. It has taken a **copy** along. That's why `n` mustn't change afterwards: *effectively final*.

:::note
kind: warning
title: The workaround with an array of one
text: "`int[] n = {0}; list.forEach(x -> n[0]++);` compiles. It gets round the rule, and with a parallel stream gives wrong numbers. If you feel the need for it, there's nearly always a better method: `count`, `sum`, `collect`."
:::

## Exceptions don't fit

`Function` doesn't declare any checked exceptions. So `paths.map(p -> Files.readString(p))` doesn't compile: `IOException`.

:::compare
title: What to do?
tabs:
  - label: A method of your own
    text: |
      ```java
      String read(java.nio.file.Path p) {
          try { return java.nio.file.Files.readString(p); }
          catch (java.io.IOException e) { throw new java.io.UncheckedIOException(e); }
      }
      ```
      Then `.map(this::read)`. Clean, and it has a name.
  - label: A plain loop
    text: |
      `for (Path p : paths) …`. Exceptions just work. No shame at all.
  - label: Collecting results
    text: |
      If one mistake mustn't stop the rest: return a result object (`Ok` / `Failed`) from the lambda, and sort them out at the end.
:::

:::sort
prompt: Lambda, method reference or a named method?
buckets: [Lambda, Method reference, A named method]
items:
  - {text: "Get the name of a customer", into: Method reference, why: "`Customer::name`"}
  - {text: "Amount over 500 and city Pune", into: Lambda, why: "Short, readable on the spot. (If it's used twice: name it.)"}
  - {text: "Twelve lines of discount calculation", into: A named method, why: "Can be tested, and has a name in the stack trace."}
:::

:::order
prompt: "Read a method you don't know that takes a lambda"
items:
  - "Look at the parameter's type: `Function<? super T, ? extends K>`"
  - "What goes in? (T, for example an order)"
  - "What should come out? (K, a key)"
  - "Write the lambda: `o -> o.city()`"
  - "Can it be shortened to `Order::city`?"
why: "The type tells you everything. \"What does it give me, what does it want back?\""
:::

:::video
youtube_id: tj5sLSFjVj4
title: "Lambda Expressions in Java - Full Simple Tutorial"
channel: Coding with John
minutes: 13
why: "Shows why they exist, starting with the long form."
:::

:::think
prompt: |
  In a service there are five places with the same pattern: try something, on an error wait briefly, try again, at most three times. Each time copied, each time slightly different. How do you make one method out of it, and what should be a parameter?
answer: |
  The middle is different, everything around it's the same. So the middle becomes the slip:

  ```java
  <T> T retry(int attempts, java.time.Duration pause, java.util.concurrent.Callable<T> work) throws Exception {
      for (int i = 1; ; i++) {
          try { return work.call(); }
          catch (java.io.IOException e) {
              if (i == attempts) throw e;
              Thread.sleep(pause.toMillis() * i);
          }
      }
  }
  int[] calls = {0};
  retry(3, java.time.Duration.ofMillis(1), () -> { if (++calls[0] < 3) throw new java.io.IOException("busy"); return "ok"; })   // "ok"
  ```

  - `Callable` instead of `Supplier`, since it's allowed to throw exceptions.
  - Only `IOException` is retried. Trying a `NullPointerException` three times makes no sense.
  - Parameters: number and pause. Not eight more "just in case".

  And the question that no signature answers: **may** it be repeated at all? If `work` books ₹500 and only the answer got lost, then after three attempts there are three bookings. That has a module of its own later on (idempotency).
:::
