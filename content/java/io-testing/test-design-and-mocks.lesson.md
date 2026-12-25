---
title: The tester in the wall socket
level: intermediate
minutes: 10
summary: "An electrician doesn't plug a new fridge into a new socket to see whether it works. They take a small tester. Stand-ins in tests are this tester. Which kinds there are, and why too many of them prove nothing."
outcomes:
  - Choose between stub, fake and mock
  - Use Mockito in a targeted way
  - Take a real database in the test
  - Recognise over-mocked tests
key_points:
  - Replace only what's slow, expensive or uncertain.
  - Stub delivers answers. Mock checks calls. Fake really works, only small.
  - Check calls only if the call is the result.
  - A real database in a container beats H2 and mocks.
  - If the test repeats the code, it proves nothing.
references:
  - {kind: article, title: "Mocks Aren't Stubs", url: "https://martinfowler.com/articles/mocksArentStubs.html", source: Martin Fowler, minutes: 20, why: "The article that ordered the terms, and still the best on the subject."}
  - {kind: docs, title: "Mockito", url: "https://site.mockito.org/", source: Mockito, minutes: 5, why: "Short, and with the most important advice: don't mock everything, don't mock types you don't own."}
  - {kind: docs, title: "Getting started with Testcontainers for Java", url: "https://testcontainers.com/guides/getting-started-with-testcontainers-for-java/", source: Testcontainers, minutes: 15, why: "A real PostgreSQL for the duration of a test."}
interview:
  - q: What's the difference between a stub and a mock?
    level: beginner
    a: "A stub returns prepared answers so that my code can run, and I check the result. With a mock I check whether and how it was called. I use the second only if the call itself is the effect, such as an email being sent. If I check every call, the test nails down how it's implemented, and breaks with every rebuild."
  - q: How do you test code that talks to the database?
    level: intermediate
    a: "With the real database in a container, Testcontainers starts the same PostgreSQL version as in production. A mocked repository doesn't tell me whether the SQL is right, whether the constraint applies or the mapping's correct. H2 behaves differently in the details. I keep the business logic separate, so that it can be tested without a database, then a few of these slower tests are enough."
---
The electrician has fitted a new socket. Do they carry a fridge in to test it? No. They plug in a small **tester**, three lights, done.

And the other way round: the fridge manufacturer doesn't test in your kitchen but at a test bench that delivers 230 volts, and sometimes deliberately 180.

In tests, such **stand-ins** replace what's slow, expensive or uncertain: payment provider, email, foreign services, clock.

:::cards
title: Three kinds
items:
  - {front: "Stub", back: "Gives prepared answers. \"If you're asked about INR, say 83.\""}
  - {front: "Mock", back: "Remembers who called it, and you check it. \"Was exactly one email sent?\""}
  - {front: "Fake", back: "Really works, only simpler. A repository with a HashMap instead of a database."}
:::

```java
import static org.mockito.Mockito.*;
interface Rates { double rate(String currency); }
interface Mailer { void send(String to, String text); }

class Checkout {
    private final Rates rates; private final Mailer mailer;
    Checkout(Rates rates, Mailer mailer) { this.rates = rates; this.mailer = mailer; }
    long pay(String user, long usd) {
        long inr = Math.round(usd * rates.rate("USD"));
        mailer.send(user, "Paid: " + inr);
        return inr;
    }
}

Rates rates = c -> 83.0;                       // a stub, without a library
Mailer mailer = mock(Mailer.class);            // a mock
new Checkout(rates, mailer).pay("asha", 10)    // 830
verify(mailer).send("asha", "Paid: 830");
```

Look at the first line: for an interface with one method a **lambda** is enough. You don't always need Mockito.

:::quiz
questions:
  - q: "In the example, would you add `verify(rates).rate(\"USD\")`?"
    options: ["Yes, for safety", "Yes, always all", "Only in CI", "No: the result 830 already shows that the rate was used. The check would only nail down the inside"]
    answer: 4
    why: "If tomorrow the rate comes from a cache, the behaviour's the same, but this test would be red."
  - q: "And `verify(mailer)…`?"
    options: ["Superfluous too", "Forbidden", "Sensible: the email isn't in the return value. The call IS the effect", "Only for errors"]
    answer: 3
    why: "Rule of thumb: check **questions** by their result, **commands** by their call."
:::

## Provoke errors

A stand-in is best at what you hardly ever see in reality:

```java
Rates down = mock(Rates.class);
when(down.rate("USD")).thenThrow(new RuntimeException("timeout"));
Mailer m2 = mock(Mailer.class);
try { new Checkout(down, m2).pay("asha", 10); } catch (RuntimeException e) { System.out.println(e.getMessage()); }   // timeout
verifyNoInteractions(m2);                      // no confirmation without a payment!
```

Timeout, "card declined", half an answer. Exactly those paths that are otherwise tested for the first time in operation.

## When there's nothing left to test

:::slides
title: The over-mocked test
nodes:
  t: client 0,1.4 Test
  s: service 5,1.4 OrderService
  a: note 10,0 Mock repository
  b: note 10,1.4 Mock calculator
  c: note 10,2.8 Mock mapper
frames:
  - title: "Everything replaced"
    text: "Calculator returns 100, mapper returns `dto`, repository returns `order`. The test checks that `dto` comes back."
    links: ["t -> s", "s -> a", "s -> b", "s -> c"]
    hot: [a, b, c]
  - title: "What did it prove?"
    text: "That Mockito works. The calculator could be totally wrong. And if you rebuild something, it's red although nothing's broken."
    links: ["t -> s", "s ..> a", "s ..> b", "s ..> c"]
    hot: [t]
  - title: "Better"
    text: "Calculator and mapper **real**: they're your own code, fast and deterministic. Replace only the edge."
    links: ["t -> s", "s -> b: real", "s -> c: real", "s ..> a: fake"]
    hot: [b, c]
:::

:::sort
prompt: Replace or take the real one?
buckets: [Replace, Take the real one]
items:
  - {text: "Payment provider", into: Replace, why: "Costs money, and you need to see it fail too."}
  - {text: "Your own price calculator", into: Take the real one, why: "Pure logic."}
  - {text: "A record or a List", into: Take the real one, why: "Never mock data. `new Order(…)`."}
  - {text: "PostgreSQL", into: Take the real one, why: "In a container, in tests of its own."}
  - {text: "The clock", into: Replace, why: "`Clock.fixed(…)`"}
:::

## The database: real

:::compare
title: Three ways to test a repository
tabs:
  - label: Mock
    text: |
      `when(repo.findOpen()).thenReturn(…)`. You're testing your own prepared answer. Whether the SQL is right: unknown.
  - label: H2 in memory
    text: |
      Fast, but a **different** database. `jsonb`, `ON CONFLICT`, upper and lower case, locks: all a bit different. Green here, red there.
  - label: Testcontainers
    text: |
      Starts a real PostgreSQL in Docker, the same version as in production. A few seconds once at the start, then fast. The normal way today.
:::

:::note
kind: tip
title: Don't mock types you don't own
text: "Don't imitate the classes of a foreign library (HTTP client, AWS SDK): you're only guessing how they behave. Put a small interface of your own in front (`PaymentGateway`), replace **that** one in the tests, and check the real adapter separately, against a test server or the provider's sandbox."
:::

:::order
prompt: "A service without tests, with ten dependencies. How do you get at it?"
items:
  - "Which of them are pure logic? Leave them real"
  - "Which are at the edge? Put a small interface in front"
  - "Write a simple fake for the most important ones"
  - "Test the most important run from outside"
  - "Then errors: what if payment fails?"
why: "A fake (repository with a map) is written once and used by 50 tests. Fifty times `when(…).thenReturn(…)` is more code, and every one of them knows the inside."
:::

:::video
youtube_id: MztH6vkeFVk
title: "Mock, When and ThenReturn with Mockito - JUnit Tutorial"
channel: Aneesh Mistry
minutes: 11
why: "The three basics of Mockito in one example."
:::

:::think
prompt: |
  1,200 unit tests, all green, 85% coverage. On Friday it's released, on Saturday no order goes through: the new column is called `delivery_note`, the code writes `deliveryNote`. How could that happen with so many tests, and which **one** test would've found it?
answer: |
  All 1,200 replaced the database by a mock. The mock accepts anything. Each part was right in itself, and nobody checked the **joint** between code and table.

  The one test: start a real database, run the migrations, save an order, read it again, compare.

  ```text
  @Test void orderSurvivesTheRoundTrip() {
      repo.save(new Order("o1", "leave at the gate"));
      assertEquals("leave at the gate", repo.find("o1").orElseThrow().deliveryNote());
  }
  ```

  Ten lines, a few seconds. It checks at once: does the migration run? Do the names match? The types? The mandatory fields?

  For every edge there's such a "round trip":

  - Database: save and read.
  - JSON: write and read, and compare with a file showing what the app expects.
  - Queue: send and receive.
  - And one end to end: place an order, pay, see it.

  Unit tests answer: *does each part do what I think it does?* These answer: *do the parts fit together?* You need both, and 1,200 of one kind don't replace a single one of the other. Coverage couldn't show you this either: the line **ran**. Only with nobody behind it.
:::
