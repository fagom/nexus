## 1
### Shape: arrange, act, assert

Think of a **science-lab experiment**. You set up the apparatus (arrange), press the button or add the chemical (act), and note whether the result matches the prediction (assert). A good experiment tests *one* thing, has an obvious purpose, and anyone who reads the lab notebook later can tell what was being checked and why it failed. A good **unit test** is the same: a tiny, repeatable experiment on one small piece of code.

The caption: *"Each test sets up, does one thing and checks it."* The picture shows one box: `arrange (inputs)`.

### Why tests at all

For a Senior Staff engineer the honest answer is not "to find bugs" but:

1. **Confidence to change code.** A suite of fast tests lets you refactor, upgrade a library or change the JDK and know within a minute whether behaviour held
2. **Executable documentation** of what the code is supposed to do, which never goes stale as comments do
3. **Design pressure:** code that is hard to test is usually doing too much or is tangled with the outside world (databases, clocks, networks)
4. **A safety net for a team:** the next person's change can't silently break your rule

### JUnit 5

**JUnit** is Java's standard test framework (JUnit 5, "Jupiter", is current):

```java
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class FareCalculatorTest {

    @Test
    void childUnderFiveTravelsFree() {
        // Arrange: set up the object and inputs
        var calculator = new FareCalculator();
        var passenger = new Passenger("Mira", 4);

        // Act: do exactly one thing
        long fare = calculator.fareFor(passenger, 1000_00);

        // Assert: check the outcome
        assertEquals(0, fare);
    }
}
```

Run it with Maven (`mvn test`), Gradle (`gradle test`) or the IDE. Each `@Test` method is independent: JUnit creates a **new instance of the class for every test** so state can't leak between them.

### Arrange–Act–Assert (also "Given–When–Then")

```
 Arrange  →  create the object under test and its inputs
 Act      →  call ONE method (the behaviour being tested)
 Assert   →  verify the result (or the effect)
```

Keep the three parts visible (a blank line between them, or comments). If a test's "Act" section has five calls, you're testing a scenario, not a unit; if the "Arrange" is 40 lines, the code needs a simpler design or a test builder.

### Name tests by behaviour

A test name is the failure message you'll read at 6 p.m. on a Friday:

```
testFare1()                                    ✗ says nothing
childUnderFiveTravelsFree()                    ✓ states the rule
seniorOver60GetsFortyPercentDiscount()         ✓
fareIsNeverNegative()                          ✓
throwsWhenAgeIsNegative()                      ✓
```

Use `@DisplayName("child under five travels free")` for prose names. A good name has the *scenario* and the *expected outcome*; a reader should know what broke without opening the file.

### Assertions with useful failures

```java
assertEquals(expected, actual);                         // expected first: the message reads "expected <X> but was <Y>"
assertTrue(order.isPaid(), "order should be paid after capture");
assertNotNull(result);
assertThrows(IllegalArgumentException.class, () -> calculator.fareFor(new Passenger("X", -1), 100));
assertAll("booking",                                    // report ALL failures, not just the first
    () -> assertEquals("Asha", b.passenger()),
    () -> assertEquals(2, b.seats().size()));
assertEquals(0.30, ratio, 0.001);                       // floating point: use a delta
assertTimeout(Duration.ofMillis(200), () -> service.compute());
```

Libraries like **AssertJ** give fluent, descriptive assertions with excellent failure output:

```java
assertThat(orders).hasSize(3).extracting(Order::city).containsExactly("Pune", "Delhi", "Mumbai");
assertThat(fare).isBetween(0L, 5_000_00L);
```

When `assertEquals(5, list.size())` fails, you get "expected 5 but was 3". When `assertThat(list).containsExactly("a", "b")` fails, you see the actual list's contents and the difference. Prefer the one that tells you *why*.

### Test one behaviour per test

```java
@Test void everythingWorks() {            // ✗ ten assertions about unrelated rules
    assertEquals(0, fare(child));
    assertEquals(60, fare(senior));
    assertThrows(...);
    ...
}
```

When it fails you know *something* is wrong but not what; the first failing assertion also hides the others. Prefer several small tests, each with one reason to fail. (`assertAll` is fine for several facts about **one** result.)

### What makes a good unit test (F.I.R.S.T.)

| Property | Meaning |
|---|---|
| **Fast** | Milliseconds each; thousands run in seconds, so people run them constantly |
| **Isolated** | Independent of other tests and their order; no shared mutable state |
| **Repeatable** | Same result on every machine, every run (no clock, randomness or network: step 3) |
| **Self-validating** | Pass or fail by assertion; nobody reads output to decide |
| **Timely** | Written with the code (or before it, in TDD), not months later |

### Lifecycle and structure

```java
class OrderServiceTest {
    private OrderService service;

    @BeforeEach void setUp() { service = new OrderService(new InMemoryOrders()); }      // fresh for each test
    @AfterEach  void tearDown() { /* release resources */ }
    @BeforeAll  static void once() { /* expensive, shared, read-only setup */ }

    @Nested class WhenCartIsEmpty {                                                     // group related scenarios
        @Test void checkoutIsRejected() { ... }
    }
    @Disabled("flaky: tracked in TICKET-123") @Test void quarantined() { ... }
    @Tag("slow") @Test void bigImport() { ... }                                          // run selectively
}
```

Prefer `@BeforeEach` for fresh state over `@BeforeAll` shared state (shared state couples tests). Use temp directories (`@TempDir`) for files.

### What to test, what not to

Test **behaviour through the public API**, not private methods or implementation details. A test that reaches into internals breaks every refactor and tells you nothing about whether the feature works.

| Good targets | Poor targets |
|---|---|
| Business rules and calculations (fare, tax, discounts) | Getters and setters, trivial delegation |
| Branches, boundaries and error paths | The framework itself (Spring wiring "works") |
| Parsing, validation, state machines | Private helper methods directly |
| Algorithms and data structures | Everything via 100% coverage chasing |

### Coverage is a smoke detector, not a goal

100% line coverage means every line ran, not that anything was **checked**. A test with no assertions gives coverage and no protection. Use coverage (JaCoCo) to find **untested areas**, and judge quality by whether a plausible bug would make a test fail. **Mutation testing** (PIT) checks exactly that: it changes your code (flips `>` to `>=`, removes a call) and expects some test to fail; survivors reveal weak assertions.

### Reading the diagram

One box: `arrange (inputs)`. **Everything starts with controlled inputs: a test that can't state its inputs plainly is already telling you the code under test has hidden dependencies.** Say which of the three A's the line `calculator.fareFor(passenger, 1000_00)` belongs to.

### What an interviewer will push on

*"What makes a good unit test?"* "It's fast, isolated, repeatable and self-checking; tests one behaviour through the public API, follows arrange-act-assert, and has a name that states the scenario and expected result, so a failure explains itself."

*"Is 100% coverage a good goal?"* "No. Coverage shows which lines executed, not whether results were verified. I use it to spot untested areas and judge test quality by whether realistic bugs would fail a test, possibly with mutation testing."

> **New words**
> - **Unit test:** an automated check of one small piece of behaviour.
> - **JUnit 5 (Jupiter):** the standard Java test framework.
> - **Arrange–Act–Assert:** the three-part test structure.
> - **Assertion:** a check that fails the test if false.
> - **AssertJ:** a fluent assertion library.
> - **Coverage (JaCoCo):** the share of code executed by tests.
> - **Mutation testing (PIT):** checking tests by deliberately breaking the code.
> - **`@BeforeEach`:** runs before every test.

### Check yourself

**1. Why does JUnit create a new test-class instance per test?**
So state in fields can't leak from one test into another.

**2. Why is a test with no assertions harmful?**
It adds coverage and false confidence while verifying nothing.

## 2
### Cases: same test, many inputs

Rules have boundaries, and bugs live on them. The caption: *"Parameterised tests cover the boundaries cheaply."* The picture adds `act (one call)` and `assert (outcome)`: `arrange → act → assert`.

### Boundaries are where bugs live

A railway fare rule: *children under 5 travel free; ages 5–11 pay half; seniors 60 and over get 40% off; everyone else pays full.* Where could the code be wrong? At the edges: is a 5-year-old free or half? Is a 60-year-old a senior? Off-by-one mistakes (`<` vs `<=`) are among the most common defects, so test **at and around** each boundary:

| Age | Expected | Why this value |
|---|---|---|
| 0 | free | lowest valid |
| 4 | free | just below the first boundary |
| 5 | half | exactly on the boundary |
| 11 | half | top of the child range |
| 12 | full | just above |
| 59 | full | just below senior |
| 60 | 40% off | exactly on the boundary |
| 120 | 40% off | high end |
| -1 | error | invalid |

That's **nine cases for one rule**, and writing nine near-identical `@Test` methods is tedious and noisy.

### Parameterised tests

JUnit's `@ParameterizedTest` runs one test body over many inputs:

```java
@ParameterizedTest(name = "age {0} pays {1} paise on a ₹1000 ticket")
@CsvSource({
    "0,   0",
    "4,   0",
    "5,   50000",
    "11,  50000",
    "12,  100000",
    "59,  100000",
    "60,  60000",
    "120, 60000"
})
void fareByAge(int age, long expected) {
    assertEquals(expected, new FareCalculator().fareFor(new Passenger("X", age), 100_000));
}

@ParameterizedTest
@ValueSource(ints = { -1, -100, Integer.MIN_VALUE })
void rejectsInvalidAges(int age) {
    assertThrows(IllegalArgumentException.class, () -> new Passenger("X", age));
}
```

Each row appears as its own test in the report with its name, so a failure says exactly which input broke (`age 60 pays 60000 paise...`). Sources:

| Source | Use |
|---|---|
| `@ValueSource` | A list of single values |
| `@CsvSource` / `@CsvFileSource` | Rows of inputs and expectations |
| `@EnumSource` | Every value of an enum: ensures new enum values get noticed |
| `@MethodSource("cases")` | Complex objects from a method returning a `Stream<Arguments>` |
| `@NullAndEmptySource` | `null` and `""` for string inputs |
| `@ArgumentsSource` | Custom provider |

```java
static Stream<Arguments> discountCases() {
    return Stream.of(
        arguments("no coupon", cart(1000), 0),
        arguments("flat 100 off", cart(1000).with("FLAT100"), 10000),
        arguments("expired coupon", cart(1000).with("OLD"), 0));
}
@ParameterizedTest(name = "{0}") @MethodSource("discountCases")
void appliesDiscount(String label, Cart cart, long expectedDiscount) { ... }
```

### Choosing cases: techniques

1. **Equivalence partitioning:** inputs that behave the same form one class (all ages 12–59 pay full); test one representative per class, plus the boundaries
2. **Boundary-value analysis:** each edge, the value just inside and just outside (as in the table)
3. **Error guessing:** `null`, empty string, empty list, zero, negative, very large, `Long.MAX_VALUE` (overflow), whitespace, Unicode, duplicate entries, unsorted input
4. **State and sequence:** actions in different orders (pay twice, cancel after ship)
5. **Decision tables:** every combination of a few boolean conditions
6. **Properties:** statements that must hold for *any* input (below)

### Testing the unhappy paths

Production fails on the cases nobody demonstrated. For each method ask: what if the input is null, empty, huge, malformed, duplicated, out of order; what if the dependency throws, times out, returns nothing? Each answer is a test.

```java
@Test void ignoresDuplicateSeatRequests() { ... }
@Test void emptyCartCannotCheckOut() { assertThrows(EmptyCartException.class, () -> service.checkout(emptyCart)); }
@Test void totalDoesNotOverflowForHugeQuantities() { assertThrows(ArithmeticException.class, () -> Math.multiplyExact(Long.MAX_VALUE, 2)); }
```

### Property-based testing

Instead of hand-picked examples, state a **property** and let a library generate hundreds of random inputs (jqwik, junit-quickcheck):

```java
@Property
void sortingIsIdempotent(@ForAll List<Integer> xs) {
    var once = sorted(xs);
    assertEquals(once, sorted(once));                       // sorting twice = sorting once
}
@Property
void fareIsNeverNegativeAndNeverAboveFull(@ForAll @IntRange(min = 0, max = 120) int age, @ForAll @LongRange(min = 0, max = 10_000_000) long base) {
    long fare = calc.fareFor(new Passenger("X", age), base);
    assertTrue(fare >= 0 && fare <= base);
}
```

When it finds a failure, it **shrinks** the input to the smallest failing example (a list of two elements rather than two hundred). Excellent for parsers, serialisation round-trips (`decode(encode(x)) == x`), sorting and algorithms, and money arithmetic.

### Keep tests readable: builders and data

```java
Order order = anOrder().withCity("Pune").withStatus(PAID).withTotal(250_000).build();      // test data builder
```

Hide irrelevant detail in builders so each test shows only what matters for *that* scenario. Avoid giant shared fixtures that every test depends on: changing one value then breaks 40 tests for unrelated reasons.

### Don't test the framework or repeat the implementation

```java
// ✗ mirrors the production code: if both are wrong the same way, the test passes
assertEquals(base * 60 / 100, calc.seniorFare(base));
// ✓ states a known example
assertEquals(60_000, calc.seniorFare(100_000));
```

Use concrete expected values from the specification, not recomputed ones.

### Reading the diagram

Three boxes: `arrange (inputs)`, `act (one call)` and `assert (outcome)`. **A parameterised test keeps the second and third boxes fixed and feeds the first box a table of rows: the one call and the one check are written once.** Say which input rows you would add for a rule "orders of 10 or more items get free delivery".

### What an interviewer will push on

*"How do you decide which test cases to write?"* "I partition inputs into classes that behave the same and test each class plus the boundaries just inside and outside, then add error-guessing cases like null, empty, negative, overflow and duplicates, and unhappy paths from failing dependencies. Parameterised tests keep that cheap."

*"What is property-based testing?"* "Instead of fixed examples I state an invariant that must hold for all inputs, such as 'decode of encode returns the original', and the library generates many random inputs and shrinks any failure to a minimal example."

> **New words**
> - **Boundary value:** an input at the edge of a rule.
> - **Equivalence class:** a group of inputs treated the same.
> - **Parameterised test:** one test body run with many inputs.
> - **`@CsvSource` / `@MethodSource`:** ways to supply test data.
> - **Property-based test:** checks an invariant over generated inputs.
> - **Shrinking:** reducing a failing input to a minimal one.
> - **Test data builder:** a helper creating objects for tests.
> - **Off-by-one:** a boundary error such as `<` for `<=`.

### Check yourself

**1. For "age 60 and over get a discount", which ages must you test?**
At least 59 and 60 (the boundary), plus a high value and an invalid one.

**2. What does a failing property test report beyond the failure?**
A shrunk, minimal failing input.

## 3
### Determinism: control the world

A test that sometimes fails is worse than none. The caption: *"Pass in a `Clock` instead of calling `now()`."* The picture's last box: `CI (every change)`, the place flaky tests do their harm.

### The flaky test

```java
class Coupon {
    boolean isValid(Instant expiry) {
        return Instant.now().isBefore(expiry);          // reads the real clock
    }
}

@Test void couponValidUntilExpiry() {
    var expiry = Instant.parse("2026-12-31T23:59:59Z");
    assertTrue(new Coupon().isValid(expiry));            // passes today; on 1 Jan 2027 it fails, forever
}
```

The test depends on **when it runs**. It passes on the day it was written and breaks at midnight on New Year's Eve with no code change. Hidden inputs like these make tests **non-deterministic**: the same code gives different results. Common culprits:

| Hidden input | Symptom |
|---|---|
| The current **time** (`now()`, `System.currentTimeMillis()`) | Fails near midnight, month ends, DST changes, leap days, in other time zones |
| **Randomness** (`Math.random()`, `UUID.randomUUID()`) | Fails 1 time in 50 |
| **Thread timing** (`Thread.sleep(100)` then assert) | Fails on a slow CI machine |
| **Order of tests** or shared static state | Passes alone, fails in the suite |
| **Hash iteration order** (`HashMap`, `Set.of`) | Assertions on lists built from sets |
| **The environment** (default locale, time zone, file paths, environment variables) | Passes on the laptop, fails in CI |
| **The network, a real database, a third-party API** | Fails when the service is slow or down |
| **Floating-point** equality | Fails by 1e-16 |

### Inject the dependency

The fix is **dependency injection**: don't reach out into the world, *receive* it. For time, Java provides `java.time.Clock`:

```java
class Coupon {
    private final Clock clock;
    Coupon(Clock clock) { this.clock = clock; }

    boolean isValid(Instant expiry) { return clock.instant().isBefore(expiry); }   // asks the supplied clock
}

// production
new Coupon(Clock.systemUTC());

// test: time stands still at a chosen moment
Clock fixed = Clock.fixed(Instant.parse("2026-12-25T10:00:00Z"), ZoneOffset.UTC);
var coupon = new Coupon(fixed);
assertTrue(coupon.isValid(Instant.parse("2026-12-31T23:59:59Z")));
assertFalse(coupon.isValid(Instant.parse("2026-12-24T00:00:00Z")));
```

Now the test says exactly **when** it is, and passes in 2026, 2036 and on any machine. You can test boundary moments (one millisecond before expiry, exactly at expiry, DST transitions, 29 February) which would be impossible with the real clock.

A mutable test clock lets you move time forward inside one test (to check a cache expiry or a token timeout) without sleeping:

```java
class MutableClock extends Clock { Instant now; ... void advance(Duration d) { now = now.plus(d); } }
cache.put("k", "v");
clock.advance(Duration.ofMinutes(31));
assertNull(cache.get("k"));                              // 30-minute TTL expired: no Thread.sleep(1_800_000) needed
```

### The same idea for other hidden inputs

| Hidden input | Make it a parameter |
|---|---|
| Time | `Clock` |
| Randomness | `RandomGenerator` or `Random` seeded with a fixed value (`new Random(42)`); an id generator interface (`Supplier<UUID>`) |
| File system | `Path` parameters + `@TempDir` |
| Environment variables, config | A config object passed in |
| Time zone, locale | Pass explicitly: `ZoneId`, `Locale` |
| Sleeping/waiting | An abstraction (`Sleeper`) or a scheduler you can step |
| Threads | An `Executor` you can replace with a direct (same-thread) executor in tests |
| Network | An interface (a "gateway") with a fake (next lesson) |

The code becomes better too: dependencies are visible in the constructor and the class is easier to reuse.

### Testing concurrent code without sleeps

```java
// ✗ flaky: hopes 100 ms is enough
service.sendAsync(msg);
Thread.sleep(100);
assertTrue(sent.contains(msg));

// ✓ wait for the condition with a timeout (Awaitility)
service.sendAsync(msg);
await().atMost(Duration.ofSeconds(2)).untilAsserted(() -> assertTrue(sent.contains(msg)));

// ✓ better: make the work synchronous in the test using a direct executor, or join on the returned CompletableFuture
service.sendAsync(msg).join();
```

A `sleep` that is too short makes the test flaky on a slow machine; one that is long enough makes the suite slow. Wait on a **condition**, not a duration.

### Flaky tests are a team problem

A test that fails 1 time in 20 teaches everyone to **re-run until green** and to ignore red builds, and then a real failure is ignored too. Policy that works:

1. **Never** merge with a known flaky test unquarantined
2. **Quarantine** (`@Disabled("flaky, TICKET-456")` or a tag excluded from the main build) and fix within days
3. **Track** flake rates in CI (many CI systems report them)
4. **Reproduce:** run the test in a loop (`@RepeatedTest(200)`), with random order, on a constrained CPU
5. Find the **hidden input** from the table above, make it explicit, control it

### Running tests: CI

The last box in the picture is **CI**, continuous integration: on every push, a server builds the project and runs the tests, so a breaking change is caught within minutes and before merge:

```
developer pushes → CI builds → unit tests (seconds) → integration tests (minutes) → report → merge allowed only if green
```

Practical guidelines:

- Keep the **unit test stage under ~5 minutes** (ideally 1–2); slow suites get skipped
- Run tests in a **clean environment**, the same JDK and OS image each time
- Make the build **fail** on test failures, and publish reports and coverage
- Run the test suite in **random order** occasionally to expose coupling (`junit.jupiter.testmethod.order.default`, or Surefire's `runOrder=random`)
- **Parallelise** test execution (`junit.jupiter.execution.parallel.enabled=true`) only for properly isolated tests
- Cache dependencies (`~/.m2`) to keep builds fast
- Show **fast feedback locally** with an IDE or `mvn -q test -Dtest=FareCalculatorTest`

### The test pyramid

```
        /\         few  end-to-end / UI tests (slow, brittle, high confidence in whole flows)
       /  \
      /----\       some integration tests (a real database or HTTP layer: minutes)
     /      \
    /--------\     many unit tests (milliseconds, precise failures)
```

Most tests should be unit tests, because they're fast and pinpoint failures; a smaller number of integration tests verify the pieces connect (the next lesson); a handful of end-to-end tests cover key user journeys. An inverted pyramid (mostly slow UI tests) gives slow, flaky pipelines.

### The whole answer, in one minute

> "A good unit test is a small, fast, isolated experiment with one reason to fail: arrange the inputs, act with one call through the public API, assert the outcome, with a name that states the behaviour. I use parameterised tests to cover boundaries and equivalence classes cheaply, add unhappy-path and error-guessing cases, and property-based tests for invariants. Tests must be deterministic, so I make hidden inputs explicit: a `Clock` instead of `now()`, seeded or injected randomness, temp directories, waiting on conditions instead of sleeping. Flaky tests are quarantined and fixed because they teach the team to ignore red builds. Everything runs on CI for every change, shaped like a pyramid: many fast unit tests, fewer integration tests, a few end-to-end journeys; and coverage points at untested code but isn't the goal."

### Reading the diagram

Four boxes: `arrange (inputs)`, `act (one call)`, `assert (outcome)` and `CI (every change)`. **The first three form one test; the last box runs thousands of them on every change, which is why each must be fast and repeatable: a test that depends on today's date will fail on CI on the one day nobody is ready.** Say what you would inject to make a test of a "token expires after 15 minutes" rule run in microseconds.

### What an interviewer will push on

*"How do you test code that depends on the current time?"* "Inject a `java.time.Clock` instead of calling `now()` directly. Production uses the system clock; tests use a fixed or mutable clock, so I can test exact boundaries and advance time without sleeping, and the result is the same every day."

*"What do you do about flaky tests?"* "Treat them as bugs: quarantine them so they don't block or train people to ignore failures, find the hidden input such as time, randomness, ordering, threads or network, and make it explicit and controlled. I replace sleeps with waiting on a condition."

> **New words**
> - **Deterministic:** the same input always gives the same result.
> - **Flaky test:** one that passes and fails without code changes.
> - **`Clock`:** the `java.time` abstraction of the current time.
> - **Dependency injection:** supplying dependencies from outside.
> - **Awaitility:** a library for waiting on asynchronous conditions.
> - **CI (continuous integration):** automated build and test on every change.
> - **Test pyramid:** many unit tests, fewer integration, fewest end-to-end.
> - **Quarantine:** isolating a flaky test from the gating build.

### Check yourself

**1. Why is `Thread.sleep(100)` followed by an assertion a bad test?**
It's timing-dependent: too short fails on slow machines, long enough slows the suite; wait on a condition instead.

**2. What makes a test using `Clock.fixed(...)` repeatable?**
Time is an explicit, fixed input rather than the machine's current time.
