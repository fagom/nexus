---
title: The sealed envelope
level: intermediate
minutes: 9
summary: "You ask for a train. One clerk says nothing at all, the other hands you an envelope: \"It may be empty, open it.\" With Optional a method says honestly that there might be no result."
outcomes:
  - Return Optional where it belongs
  - Get a value out without get()
  - Know where Optional has no business
  - Design methods that are hard to misuse
key_points:
  - Optional as a return value says "there may be nothing".
  - map, filter, orElseGet, orElseThrow. Never a bare get().
  - Not for fields, parameters or collections.
  - Good methods say everything in their signature.
references:
  - {kind: docs, title: "Using Optionals", url: "https://dev.java/learn/api/streams/optionals/", source: dev.java, minutes: 12, why: "With clear rules for good and bad use."}
  - {kind: docs, title: "Optional", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/Optional.html", source: Oracle, minutes: 6, why: "All methods. Notice the API note: intended mainly for return values."}
  - {kind: article, title: "Data-Oriented Programming in Java", url: "https://www.infoq.com/articles/data-oriented-programming-java/", source: "Brian Goetz, InfoQ", minutes: 20, why: "When \"there or not there\" isn't enough and you need several outcomes."}
interview:
  - q: Where do you use Optional and where not?
    level: beginner
    a: "As a return value, when it's normal that there's nothing, such as findByEmail. Not for fields, it isn't serialisable and costs an object. Not as a parameter, there the caller would have to pack it up, better two methods. And not for collections, an empty list is enough."
  - q: What's the difference between orElse and orElseGet?
    level: intermediate
    a: "The argument of orElse is always evaluated, even if there's a value. With orElseGet the supplier only runs if it's empty. With a constant it doesn't matter. But orElse(createUser()) creates a user every time, that's a real bug and not just slow."
---
At the railway enquiry counter. You ask: "Is there a night train to Goa?"

- **Clerk A** shrugs and says nothing. You go to the platform, and there's no train. (`null`)
- **Clerk B** hands you an envelope. On it: *"May be empty. Open it here."* (`Optional`)

The second isn't friendlier but **more honest**. You can't forget to look inside.

```java
record User(String name, String city) {}
var users = Map.of("a@x.in", new User("Asha", "Pune"));

Optional<User> find(String email) { return Optional.ofNullable(users.get(email)); }

find("a@x.in").map(User::city).orElse("unknown")           // "Pune"
find("z@x.in").map(User::city).orElse("unknown")           // "unknown"
```

With `User find(String email)` nobody would see that `null` may come back. The type now says it, and the compiler makes sure you deal with it.

:::slides
title: With the envelope through the stations
nodes:
  f: worker 0,1.4 find
  m: worker 4,1.4 map | city
  g: worker 8,1.4 filter | not blank
  e: user 12,1.4 orElse
frames:
  - title: "Something's in it"
    text: "Each station opens it, does its work, and closes it again."
    links: ["f ~> m: [Asha]", "m ~> g: [Pune]", "g ~> e: [Pune]"]
    hot: [e]
  - title: "Empty"
    text: "An empty envelope is simply passed on. No station runs, nothing crashes."
    links: ["f ..> m: [ ]", "m ..> g: [ ]", "g ..> e: [ ]"]
    hot: [e]
:::

## Getting it out

:::compare
title: Five ways, and one you don't take
tabs:
  - label: "orElse / orElseGet"
    text: |
      `orElse("unknown")`: a finished replacement value.

      `orElseGet(() -> load())`: **only** runs if it's empty.
  - label: orElseThrow
    text: |
      `orElseThrow(() -> new NotFoundException("user " + id))`: if without it there's no point in going on. The most common in services.
  - label: "ifPresentOrElse"
    text: |
      `ifPresentOrElse(u -> greet(u), () -> register())`: do something instead of returning something.
  - label: Not get()
    text: |
      `get()` without a look throws `NoSuchElementException`. Then you could have stayed with null. And `if (o.isPresent()) o.get()` is the old null check in new clothes.
:::

The difference between `orElse` and `orElseGet` is more than speed:

```java
String create() { System.out.println("creating!"); return "guest"; }
Optional.of("asha").orElse(create())                       // prints "creating!"  → "asha"
Optional.of("asha").orElseGet(() -> create())              // prints nothing      → "asha"
```

If `create()` writes something to the database, you've got a guest too many with every call.

:::quiz
questions:
  - q: "`Optional<List<Order>> findOrders(long customer)`. What do you change?"
    options: ["Nothing", "Return List<Order>, empty if there are none", "null instead of Optional", "Optional<Order[]>"]
    answer: 2
    why: "Otherwise there are two kinds of \"nothing\": an empty envelope and an envelope with an empty list. What's the difference? Nobody knows."
  - q: "A method returns `Optional<User>`, and in one place inside: `return null;`"
    options: ["The worst of both: the caller relies on the envelope and gets a NullPointerException", "Is the same", "Not allowed", "Good for speed"]
    answer: 1
    why: "`Optional.empty()`. Never null for an Optional."
:::

You can also pass several envelopes one after the other: `find(email).or(() -> findInArchive(email))` only looks in the archive if the first is empty. And `flatMap` is needed when the next question returns an envelope itself, otherwise you'd have an envelope within an envelope.

## Where it doesn't belong

:::sort
prompt: Optional here?
buckets: ["Yes", "No"]
items:
  - {text: "Return value of `findByEmail`", into: "Yes", why: "Exactly what it was made for."}
  - {text: "A field in a class", into: "No", why: "Keep the field nullable, and let the accessor return an Optional."}
  - {text: "A parameter: `search(String q, Optional<String> city)`", into: "No", why: "The caller has to pack things up. Two methods, or a small search record."}
  - {text: "Return value of `max()` on an empty list", into: "Yes", why: "The JDK does it like that."}
  - {text: "\"Payment declined\"", into: "No", why: "There's a reason, and an empty envelope can't say it. A sealed result."}
:::

The reason for "no" is always the same: the envelope is meant for the moment of handing over. Whoever keeps it in a drawer or demands it at the door only makes work for others.

## Methods that are hard to misuse

Optional is one example of a larger idea: **the signature tells the whole truth**.

:::order
prompt: "From `boolean book(String, String, long, boolean, boolean)` to something good"
items:
  - "Two Strings of the same type → types of their own (`SeatId`, `UserId`)"
  - "Two booleans → an enum, or two methods"
  - "`long` → `Duration` or `Money`, with a unit"
  - "`boolean` as an answer → a result that says why not"
  - "Say in the comment what happens if it's called twice"
why: "In the call it says `book(\"7A\", \"u1\", 3600, true, false)`. Seconds or milliseconds? What's true? The person who reads it can't know."
:::

:::note
kind: tip
title: What to say about null
text: "Agree in the team: nothing is `null` unless it's marked. With the annotations from JSpecify (`@NullMarked`, `@Nullable`), IDEs and tools check it. Spring Framework 7 is annotated throughout with them."
:::

:::video
youtube_id: vKVzRbsMnTQ
title: "Optionals In Java - Simple Tutorial"
channel: Coding with John
minutes: 16
why: "Shows good and bad use one after the other."
:::

:::think
prompt: |
  `User findUser(String email)` in a library is used by 60 places. It returns `null` if there's nobody. You'd like `Optional<User>`. Changing the return type breaks all 60. How do you go about it?
answer: |
  **Add first, remove later.**

  1. A new method next to the old one, with a name of its own: `Optional<User> lookupUser(String email)`. The old one now calls it: `return lookupUser(email).orElse(null);`. Not one of the 60 notices anything.
  2. Mark the old one with `@Deprecated(since = "3.2", forRemoval = true)`, and in the comment say what to use instead. Now each caller sees a warning in their IDE.
  3. Convert the callers, a few at a time. In your own repository in an afternoon, with a tool such as OpenRewrite even automatically. In doing so you'll find the three places that never checked for null. **Those** are the profit.
  4. When nobody uses it any more: remove, in a new main version.

  That's the way for every change in a public interface, whether it's a Java method, a database column or a REST field: **expand, migrate, contract**. Never two steps at once, and at every point in time everything works.

  And honest question at the beginning: is it worth it? If the method's hardly ever wrong, a `@Nullable` may be enough. It takes one minute, and the IDE warns at the same places.
:::
