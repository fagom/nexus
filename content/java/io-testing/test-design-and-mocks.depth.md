## Going deeper

Mock the boundaries you own, not value objects or types you do not control. Stubbing answers questions; verification checks that something was done, and too much of it ties tests to implementation. A fake repository often reads better than many stubbings. Integration tests against the real database, for instance with Testcontainers, catch mistakes in SQL and mappings that mocks approve. Contract tests keep a client and a server agreeing.

## Harder questions, answered

**Why do tests pass and production fail?** The mock encoded your assumption about the dependency, not its behaviour.

**What is worth testing?** Branches, boundaries, failures and concurrency. Trivial accessors are not.

## A worked example

```java
final class FailingGateway implements PaymentGateway {
    final List<String> keys = new ArrayList<>();
    public Receipt charge(String key, long cents) {
        keys.add(key);
        if (keys.size() == 1) throw new GatewayTimeout();
        return new Receipt("ok");
    }
}

@Test void retriesWithTheSameKey() {
    var gateway = new FailingGateway();
    new CheckoutService(gateway, orders).checkout("o-1");
    assertEquals(List.of("o-1", "o-1"), gateway.keys);
    assertEquals(PAID, orders.get("o-1").status());
}
```

The fake is ten lines, has no framework and states the scenario plainly. The assertion checks what matters to the business: the retry cannot charge twice.

## Common mistakes

- Mocking types you do not own; wrap them in your own interface.
- Verifying every call, so tests mirror the implementation.
- Mocking value objects that could simply be constructed.
- Using an in-memory database that behaves unlike the real one.
- Shared state between tests.

## What interviewers probe

Know the vocabulary: a stub returns canned answers, a mock also checks how it was called, a fake is a working lightweight implementation, a spy records calls on a real object. Then describe your mix: many fast unit tests of rules, fewer integration tests against real infrastructure in containers, a handful of end-to-end checks of critical journeys. Contract tests between services let each side change safely. The judgement being tested is where a given bug would be caught most cheaply.

## Check yourself

**When is verifying a call right?** When the call is the outcome, such as sending an email exactly once or not charging a card after a failed validation.

**What makes a test flaky?** Time, ordering, shared data, real networks and sleeps. Remove the source of randomness rather than retrying the test.

**Is hard-to-test code a signal?** Usually. It often means a class creates its own dependencies or mixes rules with input and output, and separating them improves the design as well as the tests.

## Practice

Take a class that calls `new HttpClient()` inside a method and refactor it until it can be tested without a network: extract an interface, inject it and write a fake. Then write one test against the real client and a local stub server, to check headers, timeouts and error parsing.

Count how many lines each test needs. A test that needs twenty lines of setup is telling you the class has too many responsibilities, and splitting it usually improves both.

## In one minute

Depend on interfaces you own and pass them in. Prefer a small fake to a web of stubs, assert outcomes rather than call sequences, verify real infrastructure with containers and test the failure paths deliberately, because those are the ones nobody exercises by hand. Keep most tests fast and free of the framework, so they are run on every change and trusted when they fail.

## One more question

**How many integration tests are enough?** Enough to cover each boundary you own: the queries, the message formats and the client's error handling. Rules with many branches belong in unit tests, where each case is cheap to add and quick to run.
