---
title: The socket doesn't care what you plug in
level: beginner
minutes: 10
summary: "A socket promises 230 volts and a shape. Whether a fan or a charger's plugged in, it doesn't mind. Interfaces are sockets. And why wrapping is mostly better than inheriting."
outcomes:
  - Write code against interfaces
  - Swap an implementation, for tests too
  - Extend behaviour by wrapping
  - Say when inheritance does fit
key_points:
  - An interface says what somebody can do, not how.
  - Whoever only knows the interface doesn't need changing when a new implementation comes.
  - Wrap instead of inherit. So abilities can be combined.
  - extends only if it really is one, and the parent class was made for it.
references:
  - {kind: docs, title: "Interfaces", url: "https://dev.java/learn/interfaces/", source: dev.java, minutes: 15, why: "Declaring, implementing, default methods."}
  - {kind: docs, title: "Inheritance", url: "https://dev.java/learn/inheritance/", source: dev.java, minutes: 20, why: "Overriding, super, abstract classes."}
  - {kind: article, title: "Mocks Aren't Stubs", url: "https://martinfowler.com/articles/mocksArentStubs.html", source: Martin Fowler, minutes: 20, why: "What interfaces make possible in tests. For later."}
interview:
  - q: Why composition over inheritance?
    level: intermediate
    a: "With extends I'm tied to the insides of the parent class. If something changes in there, my class can break without my touching it. And I've only got one parent, so combinations end in an explosion of subclasses. With composition I hold another object behind an interface, add my part and pass the rest on. That can be stacked in any order, and replaced at runtime or in the test."
  - q: Interface or abstract class?
    level: beginner
    a: "Interface first, a class can have any number of them, and they say nothing about the inside. With default methods they can even bring some behaviour along. I take an abstract class if several implementations share fields and a fixed run, where only single steps differ. Often there's then an interface plus an abstract helper class."
---
The socket in your wall makes a promise: "Three-pin plug in, 230 volts out." Whether you plug in a fan, a charger or a mixer doesn't interest it. And the fan doesn't care whether the electricity comes from a dam or a solar roof.

Because both sides only know the **shape**, each can be replaced without the other.

## Only the shape counts

```java
interface Sender {
    void send(String to, String text);
}

class EmailSender implements Sender {
    public void send(String to, String text) { System.out.println("mail to " + to + ": " + text); }
}
class SmsSender implements Sender {
    public void send(String to, String text) { System.out.println("sms to " + to + ": " + text); }
}

class Signup {
    private final Sender sender;                    // only the shape
    Signup(Sender sender) { this.sender = sender; }
    void register(String user) { sender.send(user, "Welcome!"); }
}
new Signup(new EmailSender()).register("asha");     // mail to asha: Welcome!
new Signup(new SmsSender()).register("asha");       // sms to asha: Welcome!
```

`Signup` was written once. Tomorrow WhatsApp comes, and it isn't touched.

:::diagram
title: Everybody only knows the socket
nodes:
  s: service 0,1.4 Signup
  i: gateway 4.8,1.4 Sender | interface
  e: worker 9.6,0 EmailSender
  m: worker 9.6,1.4 SmsSender
  f: worker 9.6,2.8 FakeSender | for tests
links: ["s -> i", "e -> i", "m -> i", "f -> i"]
hot: [i]
caption: "The arrows all point to the interface. Neither side knows the other."
:::

In a test you plug in something that only writes down:

```java
class FakeSender implements Sender {
    final List<String> sent = new ArrayList<>();
    public void send(String to, String text) { sent.add(to); }
}
var fake = new FakeSender();
new Signup(fake).register("ravi");
fake.sent                                           // [ravi]
```

No email leaves the building, and the test takes a millisecond.

:::quiz
questions:
  - q: "`Sender s = new SmsSender(); s.send(…)`. Which send runs?"
    options: ["The one of SmsSender: what counts is the actual object, not the type of the variable", "The one of Sender", "Both", "The compiler decides"]
    answer: 1
    why: "The variable's type determines **what** you may call. The object determines **what happens**."
  - q: "Why is it `List<String> x = new ArrayList<>()` and not `ArrayList<String> x`?"
    options: ["It's faster", "ArrayList is out of date", "Then the rest of the code depends only on the interface, and the kind of list can be swapped in one place", "It's mandatory"]
    answer: 3
    why: "The same socket principle. Your method takes a `List`, so callers can pass in any."
:::

## Now sending should be retried on failure

And logged. And limited. What do you do?

:::compare
title: Inherit or wrap
tabs:
  - label: Inherit
    text: |
      `RetryingEmailSender extends EmailSender`, `RetryingSmsSender`, `LoggingEmailSender`, `LoggingRetryingEmailSender`, `LoggingRetryingSmsSender` …

      3 kinds × 2 × 2 × 2 combinations = 24 classes. And one more ability doubles it.
  - label: Wrap
    text: |
      ```java
      class RetryingSender implements Sender {
          private final Sender inner;
          private final int attempts;
          RetryingSender(Sender inner, int attempts) { this.inner = inner; this.attempts = attempts; }
          public void send(String to, String text) {
              for (int i = 1; ; i++) {
                  try { inner.send(to, text); return; }
                  catch (RuntimeException e) { if (i == attempts) throw e; }
              }
          }
      }
      ```
      It **is** a `Sender` and **has** a `Sender`. It works for email, SMS and everything that comes.
:::

They can be stacked like boxes: `new LoggingSender(new RetryingSender(new EmailSender(), 3))`. 3 kinds + 3 wrappings = 6 classes for all 24 combinations. The pattern's called **decorator**.

## Why inheriting is risky

:::slides
title: The counting set
nodes:
  c: client 0,1.4 Caller
  k: worker 5,0 CountingSet | addAll, add
  p: worker 5,2.8 HashSet | addAll, add
  n: panel 10,1.4 Counter
frames:
  - title: "The idea"
    text: "A set that counts how many elements were ever added. `extends HashSet`, override both `add` and `addAll`, add to the counter in each."
    links: ["c -> k", "k -> n"]
    hot: [k]
  - title: "addAll with 3 elements"
    text: "Your `addAll` counts 3, and calls the parent's `addAll`."
    links: ["c ~> k: addAll(3)", "k ~> n: +3", "k ~> p: super.addAll"]
    hot: [k]
  - title: "Surprise"
    text: "The parent's `addAll` calls `add` **internally** three times, and that's *yours*. Counter: 6. You'd have to know the insides of the parent class, and they can change with every version."
    links: ["c -> k", "k -> p", "p ~> k: 3 × add", "k ~> n: +3"]
    hot: [n]
:::

:::sort
prompt: Inherit, wrap or simply use?
buckets: [extends fits, Better to wrap or use]
items:
  - {text: "`Stack` as a subclass of a list", into: Better to wrap or use, why: "Then you could also insert in the middle. (Java itself made this mistake with `java.util.Stack`.)"}
  - {text: "An exception of your own: `OrderNotFound extends RuntimeException`", into: extends fits, why: "It really is one, and the class is made for this."}
  - {text: "Reuse three helper methods from another class", into: Better to wrap or use, why: "Saving typing isn't a reason for kinship. Hold the object, call it."}
  - {text: "A framework says: \"extend `AbstractJob` and override `run`\"", into: extends fits, why: "Planned and documented for it."}
:::

:::note
kind: tip
title: Always write @Override
text: "Then the compiler checks that you really are overriding something. Without it, `equals(Person p)` instead of `equals(Object o)` is a new method that nobody calls. An hour of searching, saved by one word."
:::

:::order
prompt: "When do you introduce an interface?"
items:
  - "There's one class, used directly"
  - "A second implementation comes along, or a test needs a stand-in"
  - "Which methods do the callers really use?"
  - "Exactly those become the interface"
  - "Callers get it in their constructor"
why: "An interface for every class with a single implementation (`UserService`, `UserServiceImpl`) helps nobody. But at the edges, towards email, payment, clock and database, it's worth it early."
:::

:::video
youtube_id: hxGOiiR9ZKg
title: "The Flaws of Inheritance"
channel: CodeAesthetic
minutes: 10
why: "Shows with animation how a sensible inheritance goes wrong with a single new requirement."
:::

:::think
prompt: |
  In a shop there's `class Product`, plus `Book extends Product`, `Ebook extends Book`. `Product` has `weightKg()` for the shipping costs. What does an e-book weigh? And then a bundle comes along: a book + e-book. How would you build it?
answer: |
  The e-book returns 0, or throws an exception. Both are signs that it **isn't** a shippable product. The parent class has promised something that a child can't keep. Every place that has a `Product` has to ask now: "Or is it an e-book?"

  Describe abilities, not kinship:

  ```java
  interface Sellable { String title(); long price(); }
  interface Shippable { double weightKg(); }

  record PrintedBook(String title, long price, double weightKg) implements Sellable, Shippable {}
  record Ebook(String title, long price, String url) implements Sellable {}
  record Bundle(String title, List<Sellable> parts) implements Sellable {
      public long price() { return parts.stream().mapToLong(Sellable::price).sum() * 90 / 100; }
  }
  var b = new Bundle("Set", List.of(new PrintedBook("Java", 500, 0.8), new Ebook("Java", 300, "/x")));
  b.price()                        // 720
  ```

  - Shipping takes `Shippable`. You can't even pass an e-book to it, the compiler says no.
  - The bundle isn't a further branch in the tree, it *consists* of things for sale.

  Family trees are tempting because the real world has them ("a book is a product"). In the code, a different question helps: **who needs what from it?** The checkout: title and price. Shipping: weight. From this come small sockets instead of a large tree.
:::
