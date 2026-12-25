---
title: Confirmed, RAC or waitlisted
level: intermediate
minutes: 10
summary: "A railway ticket has exactly three possible states, and each has different details. Sealed types say so in code, pattern matching takes them apart, and the compiler counts along."
outcomes:
  - Model alternatives with sealed interfaces
  - Take objects apart with patterns
  - Leave checks for completeness to the compiler
  - Decide between a switch and a method in the class
key_points:
  - sealed means these and no others.
  - Every variant has only the fields that make sense for it.
  - The switch takes the records apart directly.
  - Without default, a new variant becomes a compile error.
  - New operations often? switch. New variants often? Methods.
references:
  - {kind: article, title: "Data-Oriented Programming in Java", url: "https://www.infoq.com/articles/data-oriented-programming-java/", source: "Brian Goetz, InfoQ", minutes: 20, why: "The thought behind it, with good examples. If you read one, then this."}
  - {kind: docs, title: "JEP 409: Sealed Classes", url: "https://openjdk.org/jeps/409", source: OpenJDK, minutes: 15, why: "The rules for permits, final and non-sealed."}
  - {kind: docs, title: "JEP 441: Pattern Matching for switch", url: "https://openjdk.org/jeps/441", source: OpenJDK, minutes: 15, why: "Patterns, conditions with when, handling of null."}
interview:
  - q: What are sealed types for?
    level: intermediate
    a: "For closed alternatives. A payment result is a success, a rejection or an error, nothing else. Each is a record with only its own fields, instead of one class with five nullable ones. A switch over it is checked by the compiler for completeness. When a fourth variant comes, I get a list of all the places to adapt."
  - q: Isn't a switch over types bad object orientation?
    level: advanced
    a: "It depends on what changes. If I often add new kinds, a method in the interface is better, then each kind brings its own behaviour along. If the kinds are fixed, but there are always new evaluations, then a switch per evaluation is better, otherwise I'd stuff display, export and tax into every class. The compiler check makes the second case safe, it used to be the big disadvantage."
---
You check your railway ticket. There are exactly three possibilities:

- **Confirmed**: coach B2, seat 41
- **RAC**: position 7 (you may board, but share a seat)
- **Waitlisted**: position 23

A fourth doesn't exist. And a waitlisted one has **no seat**, not "seat = null".

The usual class for this looks like so:

```java
class LooseTicket { String status; String coach; Integer seat; Integer position; }
```

What does it mean when `status` is "WAITLISTED" and `seat` is 41? Nobody knows. But it can be written.

## Say exactly what there is

```java
sealed interface Ticket permits Confirmed, Rac, Waitlisted {}
record Confirmed(String coach, int seat) implements Ticket {}
record Rac(int position) implements Ticket {}
record Waitlisted(int position) implements Ticket {}
```

`sealed … permits` means: these three, and no other. And every one has **only its own** fields. A waitlisted ticket with a seat can no longer be written.

## Take it apart

```java
String text(Ticket t) {
    return switch (t) {
        case Confirmed(String coach, int seat) -> "Coach " + coach + ", seat " + seat;
        case Rac(int p) -> "RAC " + p + ", you may board";
        case Waitlisted(int p) when p <= 10 -> "Waiting list " + p + ", good chances";
        case Waitlisted(int p) -> "Waiting list " + p;
    };
}
text(new Confirmed("B2", 41))      // "Coach B2, seat 41"
text(new Waitlisted(4))            // "Waiting list 4, good chances"
text(new Waitlisted(23))           // "Waiting list 23"
```

Three things at once: which kind is it, take out the fields, name them. No `instanceof`, no cast. With `when` comes a further condition. It's read from top to bottom, so the narrower case first.

:::slides
title: The compiler counts along
nodes:
  t: note 0,1.4 Ticket | sealed
  a: worker 4.6,0 Confirmed
  b: worker 4.6,1.4 Rac
  c: worker 4.6,2.8 Waitlisted
  n: worker 4.6,4.2 Cancelled | new
  s: guardrail 10,1.4 every switch
frames:
  - title: "Three variants, three cases"
    text: "Complete. No `default` necessary."
    links: ["t -> a", "t -> b", "t -> c", "a -> s", "b -> s", "c -> s"]
    hot: [s]
  - title: "A fourth comes along"
    text: "`record Cancelled(String reason) implements Ticket`. **All** the switches without it no longer compile. That's your to-do list, written by the compiler."
    links: ["t -> a", "t -> b", "t -> c", "t ~> n", "n ..> s: missing!"]
    hot: [n, s]
:::

:::quiz
questions:
  - q: "You write `default -> \"unknown\"` at the end, \"to be on the safe side\". What do you lose?"
    options: ["Nothing", "Speed", "Readability", "The check: a new variant silently ends up in default"]
    answer: 4
    why: "With closed types, leaving out `default` is the safer choice. With open ones (String, int) you need it."
  - q: "`case Waitlisted(int p)` stands before `case Waitlisted(int p) when p <= 10`. What happens?"
    options: ["Works", "The compiler refuses: the second one can never be reached", "The second one wins", "A runtime error"]
    answer: 2
    why: "The general one swallows everything. The compiler notices this too."
:::

## Results instead of exceptions

A very useful pattern: a call that can end in different ways.

```java
sealed interface PaymentResult {
    record Paid(String receipt) implements PaymentResult {}
    record Declined(String reason) implements PaymentResult {}
    record Unknown(String requestId) implements PaymentResult {}     // timeout: maybe paid!
}
```

(If they're all in the same file, `permits` can be left out.) Whoever calls it **has to** deal with `Unknown`. With a boolean `paid` this case, the most awkward of all, would've been forgotten.

:::compare
title: switch or method?
tabs:
  - label: New evaluations often
    text: |
      The kinds are fixed (three ticket states for decades). But new things are always being done with them: display, print, export as CSV, count.

      → **sealed + switch.** Each evaluation in one place. The records stay lean.
  - label: New kinds often
    text: |
      Every month a new payment provider. What's done with them (`pay`, `refund`) is fixed.

      → **Interface with methods.** Each provider brings its own behaviour, and nobody else is touched.
:::

:::sort
prompt: sealed + switch, or interface with methods?
buckets: [sealed + switch, Interface with methods]
items:
  - {text: "Shapes in a drawing program that plugins can add to", into: Interface with methods, why: "Open. You don't know them."}
  - {text: "The outcome of a check: ok, warning, error", into: sealed + switch, why: "Closed, and used everywhere differently."}
  - {text: "Export formats, a new one every quarter", into: Interface with methods, why: "`write(data)`, one class per format."}
  - {text: "Events of an order: created, paid, shipped", into: sealed + switch, why: "Known, with different data."}
:::

:::note
kind: tip
title: Also useful on a small scale
text: "`if (o instanceof String s && !s.isBlank())`: check, convert and name in one go. Replaces the old `String s = (String) o;` that follows every instanceof in older code."
:::

:::order
prompt: "Turn a class with many nullable fields into sealed types"
items:
  - "Which values does `status` take?"
  - "Which fields are filled for each status?"
  - "One record per status, with just these"
  - "A sealed interface over them"
  - "Replace the if chains by switch, without default"
  - "At the edge (database, JSON): convert back and forth"
why: "Step 2 is often an eye-opener: nobody could say for certain when `refundId` is set."
:::

:::video
youtube_id: 0Yqp50MQMQ0
title: "Java 17 Complete Guide | Records, Sealed Classes, Pattern Matching Explained"
channel: The Curious Coder
minutes: 26
why: "Connects the three building blocks using one example."
:::

:::think
prompt: |
  An `ApiResponse` has: `boolean success`, `T data`, `String error`, `Integer retryAfter`. How many combinations of "set or not" are possible, and how many make sense? Rewrite it.
answer: |
  success has 2 values, the other three each set or null: 2 × 2 × 2 × 2 = **16** combinations. Meaningful are **three**:

  ```java
  sealed interface Response<T> {
      record Ok<T>(T data) implements Response<T> {}
      record Failed<T>(String error) implements Response<T> {}
      record Busy<T>(int retryAfterSeconds) implements Response<T> {}
  }

  String show(Response<String> r) {
      return switch (r) {
          case Response.Ok<String>(var data) -> data;
          case Response.Failed<String>(var error) -> "Error: " + error;
          case Response.Busy<String>(var s) -> "Try again in " + s + " s";
      };
  }
  show(new Response.Busy<>(30))    // "Try again in 30 s"
  ```

  The remaining 13 aren't checked but **impossible**. Nobody needs a test for "success, but data is null" any more, and nobody a comment "retryAfter only set if …".

  The principle has a nice name: *make illegal states unrepresentable*. Each combination you make impossible is a bug that nobody can build in, not even you, on a Friday at 6 pm.
:::
