---
title: An experiment in the science lab
level: intermediate
minutes: 10
summary: "Set up, change one thing, observe, write down. A unit test is a school experiment that a machine repeats a thousand times. How to write tests that find bugs and aren't in the way when rebuilding."
outcomes:
  - Write tests with JUnit according to arrange, act, assert
  - Find the interesting inputs
  - Test many cases with one method
  - Recognise unreliable tests
key_points:
  - One test, one statement. The name says it.
  - Test behaviour, not the inside.
  - The edges are where the bugs are. 0, 1, exactly the limit, just over it.
  - A test that you've never seen red proves nothing.
  - Clock, chance and network from outside, otherwise it flickers.
references:
  - {kind: docs, title: "JUnit User Guide", url: "https://docs.junit.org/current/overview.html", source: JUnit, minutes: 20, why: "Read the first sections and \"Parameterized Tests\"."}
  - {kind: article, title: "The Practical Test Pyramid", url: "https://martinfowler.com/articles/practical-test-pyramid.html", source: "Ham Vocke, martinfowler.com", minutes: 35, why: "Which kind of test is good for what, with Java examples."}
  - {kind: article, title: "Mocks Aren't Stubs", url: "https://martinfowler.com/articles/mocksArentStubs.html", source: Martin Fowler, minutes: 20, why: "The bridge to the next lesson."}
interview:
  - q: What makes a good unit test?
    level: beginner
    a: "It checks one behaviour, and the name says which. It's fast, independent of other tests, and always gives the same result. If it's red, I can see from the message what's wrong. And it doesn't break if I only rebuild the inside, because it checks the result and not which private method was called."
  - q: What does 100 percent coverage tell you?
    level: intermediate
    a: "That every line ran, not that anybody checked something. A test without an assertion covers too. Low coverage in important code is a warning, high coverage is no proof. If I want to know more, I use mutation testing, for example PIT, it builds small errors into the code and looks at whether a test notices."
---
Science lesson: does salt make water boil later?

1. **Set up:** two identical pots, one with salt.
2. **Do one thing:** switch on the heat.
3. **Observe and write down:** at what temperature does each boil?

You don't change three things at once, otherwise you learn nothing. And anybody can repeat it and gets the same.

That's a unit test. The three steps have names: **arrange, act, assert**.

```java
import org.junit.jupiter.api.*;
import static org.junit.jupiter.api.Assertions.*;

class Delivery {
    static long cost(long amount) {
        if (amount < 0) throw new IllegalArgumentException("amount: " + amount);
        return amount >= 500 ? 0 : 40;
    }
}

class DeliveryTest {
    @Test
    void deliveryIsFreeFrom500() {
        long amount = 500;                       // arrange
        long cost = Delivery.cost(amount);       // act
        assertEquals(0, cost);                   // assert: expected first, then actual
    }

    @Test
    void negativeAmountIsRejected() {
        var e = assertThrows(IllegalArgumentException.class, () -> Delivery.cost(-1));
        assertTrue(e.getMessage().contains("-1"));
    }
}
```

The name is a sentence: *delivery is free from 500*. If it's red, you know what's broken before you've read a line of code. `test1` tells you nothing.

## Where the bugs live

Not at 250, and not at 3,000. At the **limit**. Is it `>` or `>=`?

:::slides
title: The interesting inputs for "free from 500"
frames:
  - title: "Two random ones"
    text: "250 → 40, 3000 → 0. Both green, whether it says `>` or `>=`. You've learned nothing."
    viz:
      - {type: array, values: [-1, 0, 250, 499, 500, 501, 3000], tones: {2: active, 6: active}}
  - title: "The limit"
    text: "499, 500, 501. Now the mistake shows up."
    viz:
      - {type: array, values: [-1, 0, 250, 499, 500, 501, 3000], tones: {3: found, 4: found, 5: found}}
  - title: "The strange ones"
    text: "0 and negative. With texts: empty, null, very long, with ₹ and हिंदी. With lists: empty, one, two equal ones."
    viz:
      - {type: array, values: [-1, 0, 250, 499, 500, 501, 3000], tones: {0: amber, 1: amber, 3: found, 4: found, 5: found}}
:::

Many cases, one method:

```java
import org.junit.jupiter.params.*;
import org.junit.jupiter.params.provider.*;

class DeliveryTableTest {
    @ParameterizedTest(name = "{0} rupees cost {1}")
    @CsvSource({"0, 40", "499, 40", "500, 0", "501, 0"})
    void costByAmount(long amount, long expected) {
        assertEquals(expected, Delivery.cost(amount));
    }
}
```

This reads like the table in the requirements. You can show it to somebody from the business side.

:::quiz
questions:
  - q: "You write a test, it's green at once. What's still missing?"
    options: ["Nothing", "Seeing it red: break the code briefly and check that the test notices", "More tests", "A comment"]
    answer: 2
    why: "Perhaps it doesn't check what you believe. An alarm system's also tried out once."
  - q: "You rename a private method, and 14 tests are red. What does that say?"
    options: ["Good tests", "Too few tests", "A bug", "They're testing the inside instead of the behaviour, and are in the way of every change"]
    answer: 4
    why: "The result for the user is the same, so the tests should stay green. That's precisely what they're for."
:::

## Tests that flicker

Green, green, red, green. After the third time everybody presses "Run again", and nobody looks any more. Then the test is worse than none.

:::sort
prompt: What makes this test flicker?
buckets: [Time, Order, Outside world, Chance]
items:
  - {text: "Fails every year on 29 February", into: Time, why: "`LocalDate.now()` in the code. Pass in a `Clock`."}
  - {text: "Passes alone, fails together with others", into: Order, why: "Shared state, usually static or in the database."}
  - {text: "`Thread.sleep(500)`, and on the build server it isn't enough", into: Time, why: "Wait for the event instead of for a time (Awaitility)."}
  - {text: "Calls the real weather service", into: Outside world, why: "A stand-in. More on that in the next lesson."}
  - {text: "Compares the output of a HashMap as text", into: Chance, why: "The order isn't promised."}
:::

```java
import java.time.*;
class Coupon {
    static boolean valid(LocalDate until, Clock clock) { return !LocalDate.now(clock).isAfter(until); }
}
var newYear = Clock.fixed(Instant.parse("2027-01-01T06:00:00Z"), ZoneId.of("Asia/Kolkata"));
Coupon.valid(LocalDate.of(2026, 12, 31), newYear)        // false
```

In operation it gets `Clock.systemDefaultZone()`, in the test it's always New Year's Day.

## How many tests, and of which kind?

:::compare
title: How many of which kind?
tabs:
  - label: Unit
    text: |
      Milliseconds. Pure logic. **Many**.
  - label: Integration
    text: |
      Seconds. With a real database. **Some**: does the SQL work, does the JSON fit?
  - label: End to end
    text: |
      Minutes. Everything together, through the browser. **Few**: can one order and pay?
:::

:::order
prompt: "A bug's reported. What do you do?"
items:
  - "Reproduce it"
  - "Write a test that shows it: red"
  - "Repair: green"
  - "Run all the others"
  - "Are there similar places?"
why: "The test before the repair proves two things: that you've found the right bug, and that it doesn't come back."
:::

:::note
kind: tip
title: Difficult to test? Listen
text: "If a test needs 40 lines of set-up, that isn't the test's problem. The class is doing too much, or fetches everything itself. Pull the calculation out into a method without a database and without a clock, and the test has three lines."
:::

:::video
youtube_id: 6uSnF6IuWIw
title: "JUnit 5 Tutorial - Crash Course"
channel: Marco Codes
minutes: 36
why: "Set-up, assertions, parameterised tests, in a real project."
:::

:::think
prompt: |
  You inherit a price calculation: 600 lines, one method, no test, nobody knows all the rules. You're to change the discount for business customers. Where do you start?
answer: |
  Not with the change, and not with cleaning up. First you need a net.

  **Write down what it does today**, right or wrong. Those are called *characterisation tests*:

  1. Take real orders from last month, a few hundred, made anonymous.
  2. Run them through the old method, and save input + result in a file.
  3. The test: the same input must give the same result.

  You don't need to understand the rules for that. If after a change 3 out of 400 are different, you see which, and can ask: was that intended?

  Now the change:

  4. Which of the 400 are business customers? For them you **expect** a difference. Write down which one beforehand.
  5. Pull out the discount into a method of its own, with the net still green.
  6. For this small method, real tests with a table and limits.
  7. Change. Only the expected ones may turn red. Update their values.

  While doing this you'll probably find a mistake that's been in there for years. Don't repair it in passing! Report it. Perhaps the accounts department has been relying on it for five years.
:::
