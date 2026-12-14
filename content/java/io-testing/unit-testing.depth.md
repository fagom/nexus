## Going deeper

JUnit creates a new instance of the test class for each method, so fields do not leak between tests. `@ParameterizedTest` runs one behaviour over many inputs. `assertThrows` returns the exception for further checks. AssertJ gives readable chains and better failure messages. Inject `Clock` so time-dependent code is testable, and use `@TempDir` for files. Tests must not depend on execution order.

## Harder questions, answered

**How do you test asynchronous code?** Wait on a condition with a timeout, or inject an executor that runs inline. A fixed `sleep` is either flaky or slow.

**What makes a good failure message?** It says what was expected, what happened and which case, so the fault is clear without a debugger.

## A worked example

```java
class DiscountTest {
    private final Clock clock = Clock.fixed(Instant.parse("2026-01-01T00:00:00Z"), ZoneOffset.UTC);

    @ParameterizedTest
    @CsvSource({"999, 0", "1000, 50", "4999, 249", "5000, 500"})
    void appliesTheTierForTheAmount(long amount, long expected) {
        assertEquals(expected, new Discounts(clock).forAmount(amount));
    }

    @Test
    void rejectsNegativeAmounts() {
        var d = new Discounts(clock);
        assertThrows(IllegalArgumentException.class, () -> d.forAmount(-1));
    }
}
```

The rows sit on both sides of each boundary, so a change from `>=` to `>` fails immediately. The expected numbers are written out rather than recomputed with the same formula as the code, which would repeat its mistakes.

## Common mistakes

- Tests with no assertion.
- Testing private methods; test the behaviour through the public ones.
- Chasing a coverage number: a line can run without being checked.
- Order-dependent tests.
- Catching exceptions by hand and forgetting to fail when none is thrown.

## What interviewers probe

Expect what makes a good test: fast, independent, repeatable, and failing for one clear reason. You may be asked to write tests for a function on the spot; list cases before code: the normal one, empty input, one element, boundaries, invalid input and large input. On test-driven development, be honest about when it helps: it suits rules with clear inputs and outputs, less so exploratory code. Mention that a bug fix starts with a test that fails for the reported reason.

## Check yourself

**Does 100% coverage mean the code is correct?** No. It means each line ran. Mutation testing, which changes the code and checks that some test fails, is a better measure of whether assertions are meaningful.

**What does JUnit do between tests?** By default it creates a new instance of the test class for each method, so fields do not carry over. Static fields do, which is why they cause surprises.

## Practice

Write tests first for a function that splits a bill between n people in paise so that the shares differ by at most one and sum to the total. Cover one person, an exact division, a remainder, zero, and invalid n. Add a test that checks the properties for many random inputs.

Then deliberately introduce an off-by-one and confirm that some test fails with a message that names the problem. A test suite you have never seen fail has not yet proved anything.

## In one minute

One behaviour per test, named after it, arranged, acted and asserted. Parameterise across boundaries, inject the clock and random seeds, assert on results and errors, and keep tests independent of order. A bug fix begins with a test that fails for the reported reason, so that it cannot return unnoticed. Fast, reliable tests are the ones that get run.

## One more question

**What should a failing test tell you?** The behaviour that broke, the input used and the expected against the actual value, without needing a debugger. Good names and specific assertions give you that for free.
