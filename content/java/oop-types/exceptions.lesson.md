---
title: The courier who calls at once
level: intermediate
minutes: 10
summary: "A bad courier says nothing and brings the parcel back after a week. A good one calls immediately: which house, what's missing. Exceptions are this call. How to write them so that the person on night duty can do something with them."
outcomes:
  - Throw early and with useful details
  - Close resources safely
  - Decide where to catch
  - Choose between checked and unchecked
key_points:
  - Fail where the mistake is, not three steps further on.
  - The message contains what was expected, and what was there.
  - Always pass on the cause.
  - Catch where you can do something about it. Otherwise let it through.
  - try-with-resources for everything that has to be closed.
references:
  - {kind: docs, title: "Exceptions", url: "https://dev.java/learn/exceptions/", source: dev.java, minutes: 25, why: "Throwing, catching, try-with-resources, exceptions of your own."}
  - {kind: docs, title: "Error Responses in Spring", url: "https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-ann-rest-exceptions.html", source: Spring, minutes: 8, why: "What \"catch in one place\" looks like in a web service."}
  - {kind: article, title: "Handling Overload", url: "https://sre.google/sre-book/handling-overload/", source: Google, minutes: 20, why: "A look ahead: what to do with errors that come from another service."}
interview:
  - q: Checked or unchecked exceptions?
    level: intermediate
    a: "Checked if the caller can expect it and do something sensible, for example a file that may be missing. Unchecked for programming errors and for everything where nobody in between can help. In most modern services, unchecked dominate, because checked ones don't get through lambdas and lead to throws Exception everywhere. Spring translates SQLException into unchecked ones too."
  - q: What's wrong with catch (Exception e) { log.error(\"failed\") }?
    level: beginner
    a: "The stack trace and the cause are lost, because e isn't passed along. The code carries on as if nothing had happened, so with half-finished data. And it catches everything, including programming errors such as a NullPointerException. I catch the specific type, where I can react, and otherwise let it through to one central place that logs it once in full."
---
A courier stands in front of a house, and flat 4B doesn't exist.

- **The bad one:** says nothing. After a week the parcel's back. Nobody knows why.
- **The good one:** calls at once. "Flat 4B doesn't exist here, there's only 4A and 4C. Order 8812."

The second call contains everything you need to solve the problem. That's how exceptions should be.

```java
record Order(String id, int quantity) {
    Order {
        if (quantity < 1 || quantity > 100)
            throw new IllegalArgumentException("quantity must be 1..100, was " + quantity + " (order " + id + ")");
    }
}
new Order("8812", 0)     // IllegalArgumentException: quantity must be 1..100, was 0 (order 8812)
```

*What* was expected, *what* was there, *which* thing. "Invalid input" would be the bad courier.

## Early is better than late

:::slides
title: Where does it go bang?
nodes:
  a: client 0,1.4 Input | null
  b: worker 3.6,1.4 Save
  c: db 7.2,1.4 Database
  d: worker 10.8,1.4 Invoice | at night
frames:
  - title: "Without a check"
    text: "The `null` travels through three stations. At 2 at night, `NullPointerException` in the invoice program. **Who** put it in there two weeks ago?"
    links: ["a ~> b", "b ~> c", "c ~> d"]
    hot: [d]
  - title: "With a check at the beginning"
    text: "`Objects.requireNonNull(city, \"city\")`. The error's there where the mistake is, and the person who made it is still sitting at the screen."
    links: ["a ~> b: stop"]
    hot: [b]
:::

## Pass on the cause

```java
class ConfigException extends RuntimeException {
    ConfigException(String message, Throwable cause) { super(message, cause); }
}

int port(String text) {
    try {
        return Integer.parseInt(text);
    } catch (NumberFormatException e) {
        throw new ConfigException("server.port is not a number: '" + text + "'", e);   // e goes along!
    }
}
port("80a")
```

You add what you know (*it's about the port*), and keep what was there (*Caused by: NumberFormatException …*). Without the `e` at the end the trail would be cold.

:::quiz
questions:
  - q: "`catch (IOException e) { return null; }`. What's bad about it?"
    options: ["Nothing, it's safe", "It's slow", "null isn't allowed", "The error disappears. Later there's a NullPointerException somewhere, and nobody finds the connection"]
    answer: 4
    why: "Swallowed exceptions are the most expensive ones. If it really doesn't matter, write a comment as to why."
  - q: "In three layers it says: catch, log, throw again. What does the log look like?"
    options: ["Clear", "The same error three times. With 1,000 errors nobody can count any more", "Empty", "Shorter"]
    answer: 2
    why: "Either log **or** throw on. Logging's done by whoever finally handles it."
:::

## Close, whatever happens

Files, database connections, locks. Whoever opens them has to close them, also if there's a bang in between:

```java
class Tap implements AutoCloseable {
    final String name;
    Tap(String name) { this.name = name; System.out.println("open " + name); }
    public void close() { System.out.println("close " + name); }
}
void use() {
    try (var a = new Tap("A"); var b = new Tap("B")) {
        System.out.println("working");
        throw new IllegalStateException("burst pipe");
    }
}
use()
```

The output: `open A`, `open B`, `working`, `close B`, `close A`, and only then does the exception carry on. In reverse order, always, even with an error. Forgotten connections are a classic: everything runs for three days, then the pool is empty.

## Where do you catch?

:::compare
title: Three good reasons to catch
tabs:
  - label: You can do something
    text: |
      A second attempt, a default value, a different source. "The recommendations service is down → show bestsellers."
  - label: You can say something
    text: |
      Add context and throw on, as above with the port.
  - label: You're the edge
    text: |
      The outermost place: the web framework, the main loop of a worker. Log **once in full**, give the user a friendly answer, and carry on with the next request.
:::

If none of the three applies: don't catch. Let it through. That isn't careless, it's honest.

:::sort
prompt: Catch here or let it through?
buckets: [Catch here, Let it through]
items:
  - {text: "In a helper method that parses a date", into: Let it through, why: "It doesn't know what to do about it. The caller does."}
  - {text: "In the loop that processes 10,000 messages", into: Catch here, why: "One broken message mustn't stop the other 9,999. Put it aside, and count."}
  - {text: "A NullPointerException in the calculation", into: Let it through, why: "A programming error. Repair it instead of hiding it."}
  - {text: "Timeout with an unimportant additional service", into: Catch here, why: "Show the page without it."}
:::

:::note
kind: insight
title: Checked and unchecked
text: "Some exceptions (`IOException`) force you to catch or declare them: *checked*. The others (`RuntimeException` and children) don't. For your own today mostly unchecked. Never `throws Exception` on everything, that says nothing at all."
:::

:::order
prompt: "Build error handling in a service"
items:
  - "Check inputs at the edge, with clear messages"
  - "In the middle: hardly any try, let through"
  - "Convert foreign exceptions into your own at the border to other systems"
  - "At the outer edge, one place that logs and answers"
  - "Never show users the stack trace"
why: "With this you've a handful of try blocks in the entire service rather than two hundred. And internals (table names, paths) don't get out."
:::

:::video
youtube_id: 1XAfapkBQjk
title: "Exception Handling in Java Tutorial"
channel: Coding with John
minutes: 13
why: "try, catch, finally, and checked versus unchecked with small examples."
:::

:::think
prompt: |
  A nightly import reads 50,000 customers from a file. Line 31,204 has a broken email address. Three developers, three suggestions: (a) break off with an exception, (b) catch and carry on, (c) collect errors and decide at the end. When's which one right?
answer: |
  It depends on **what a half-finished import means**.

  - **(a) Break off**, and undo everything (transaction): if it only makes sense as a whole. Bookings whose sum has to be zero. Better no import than half of one.
  - **(b) Catch and carry on**: only if each line is independent, **and** it's counted and reported. "49,999 imported, 1 rejected: line 31204, email 'asha@@x'". Without a report, it's the bad courier.
  - **(c) Collect**: usually the best. Check **all** lines first, without writing anything. Then the decision: up to 0.5% errors → import the good ones, and send the bad ones as a file to the person who can correct them. More → stop, since then probably not a line but the format is broken.

  The threshold in (c) is important. If somebody swaps two columns tomorrow, then *all* 50,000 emails are wrong. Whoever only "catches and carries on" then has an empty import and a green status.

  And think of the second attempt: if after correction the file's read in again, do the 49,999 come in twice? It has to be idempotent: update by customer number instead of simply adding.

  You see: the `try` is the smallest part. The question is always: **who finds out, and what can they do then?**
:::
