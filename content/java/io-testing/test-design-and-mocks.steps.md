## 1
### Seam: depend on an interface

Think of a **wall socket**. Your lamp doesn't care whether the electricity comes from the city grid, a generator or a battery pack. The socket is the agreed shape, and on the day you want to test the lamp safely, you plug it into a small battery instead of the mains. Software has the same idea: a **seam** is a place where you can swap one piece for another without editing the code around it. In tests, that's how you replace a real payment gateway, a database or an email server with something safe, fast and under your control.

The caption: *"That is where a test substitutes behaviour."* The picture shows one box: `service (under test)`.

### The problem: a service welded to the outside world

```java
class RefundService {
    void refund(String orderId) {
        var order = new OrderDao().find(orderId);                       // creates a real database access object
        var gateway = new RazorpayClient("live-key");                    // calls a real payment provider over the network
        gateway.refund(order.paymentId(), order.totalPaise());
        new SmtpMailer().send(order.email(), "Refund issued");          // sends a real email
    }
}
```

How would you test it? You'd hit a real database, move real money and email a real customer. Tests would be slow (network), flaky (provider down), dangerous (live key) and unable to simulate failures like "the provider times out". The class is welded to its collaborators with `new`.

### Introduce the seam

1. Define the **interface you need**, in your own terms
2. Have the class **receive** it (constructor injection) instead of creating it

```java
interface PaymentGateway {                                  // YOUR interface, shaped by what YOU need
    RefundResult refund(String paymentId, long paise);
}
interface Orders { Optional<Order> find(String orderId); }
interface Notifier { void send(String email, String message); }

class RefundService {
    private final Orders orders;
    private final PaymentGateway gateway;
    private final Notifier notifier;

    RefundService(Orders orders, PaymentGateway gateway, Notifier notifier) {      // dependencies are visible
        this.orders = orders; this.gateway = gateway; this.notifier = notifier;
    }

    void refund(String orderId) {
        var order = orders.find(orderId).orElseThrow(() -> new OrderNotFoundException(orderId));
        gateway.refund(order.paymentId(), order.totalPaise());
        notifier.send(order.email(), "Refund issued");
    }
}
```

Production code wires the real implementations (`RazorpayGateway implements PaymentGateway`); tests wire substitutes. The class under test is unchanged either way. This is the **dependency inversion** principle: depend on abstractions you own, not on vendor classes.

### Own the interface, don't mirror the vendor

A common mistake is an interface that copies the vendor's SDK (`RazorpayClient` with its 40 methods and vendor exception types). Instead define a **narrow interface in your domain's language** (`refund(paymentId, paise)`) and write a small **adapter** that translates to the vendor. Benefits:

- Tests substitute a tiny, comprehensible interface
- Swapping vendors (Razorpay to Stripe) touches one adapter
- Vendor types and exceptions don't leak through your whole codebase
- The adapter is the *only* thing needing integration tests against the real service

This is the **ports and adapters** (hexagonal) architecture.

### Where seams come from

| Seam type | How | Notes |
|---|---|---|
| **Constructor injection** | Pass collaborators in | Best: explicit, immutable, works with Spring (`@RequiredArgsConstructor`, or a plain constructor) |
| **Method parameter** | `process(order, clock)` | Good for per-call dependencies |
| **Functional parameter** | `Supplier<Instant>`, `Function<...>` | Light seam for one behaviour |
| **Factory / provider** | Inject a `Supplier<Connection>` | When instances are created per call |
| **Subclass and override** | Make a method overridable | A last resort in legacy code |
| **Field injection / static access** | `@Autowired` field, `Singleton.getInstance()` | Hard to test: avoid; statics are hidden global dependencies |

Why not the "magic" way: mocking frameworks can intercept `new`, statics and even final classes (Mockito's inline mock maker, PowerMock). It works, but it papers over a design problem rather than fixing it, and the tests become coupled to implementation details.

### Not everything needs a seam

Don't create an interface for every class "for testing". Pure logic (a `FareCalculator`, a `Money` type, a parser) has no external dependencies: **test it directly with real objects**. Seams belong at **boundaries**: things that are slow, nondeterministic, external or side-effecting (network, disk, database, clock, randomness, message queue, email).

### The test-double vocabulary

A **test double** is any stand-in used in place of a real collaborator (like a stunt double):

| Kind | What it does | Example |
|---|---|---|
| **Dummy** | Passed to satisfy a signature, never used | `new RefundService(null, gateway, null)` where the unused ones are irrelevant |
| **Stub** | Returns canned answers | `orders.find("A1")` always returns this order |
| **Spy** | A stub that also **records calls** for later checks | Remembers what was sent |
| **Mock** | Pre-programmed with **expectations** about calls and verifies them | "`refund` must be called once with these arguments" |
| **Fake** | A **working, simplified** implementation | An in-memory `Orders` backed by a `HashMap` |

Mocks verify **interactions** (*did it call this?*); fakes and stubs let you verify **outcomes** (*is the end state right?*). The next steps explain why outcomes usually age better.

### Reading the diagram

One box: `service (under test)`. **Everything around this box is a dependency; the next steps replace each with a double, which is only possible because the service asks for interfaces instead of constructing its own collaborators.** Say what in `new RazorpayClient("live-key")` prevents a safe test.

### What an interviewer will push on

*"How do you make code testable?"* "Depend on narrow interfaces at the boundaries, such as network, database, clock and randomness, and inject them through constructors, so tests can substitute fakes. I keep pure logic free of dependencies and test it directly."

*"Stub, mock, fake, spy: what's the difference?"* "A stub returns canned answers; a spy also records calls; a mock verifies expected interactions; a fake is a lightweight working implementation, like an in-memory repository. Dummies just fill parameters."

> **New words**
> - **Seam:** a place where behaviour can be substituted.
> - **Dependency injection:** passing collaborators in rather than creating them.
> - **Test double:** a stand-in for a real collaborator.
> - **Stub / spy / mock / fake / dummy:** kinds of test doubles.
> - **Port and adapter:** your interface and the translator to a vendor.
> - **Dependency inversion:** depend on abstractions, not concrete vendors.
> - **Boundary:** where your code meets slow or external things.

### Check yourself

**1. Why is `new RazorpayClient(...)` inside a service a testing problem?**
The test can't replace it, so it would call the real provider.

**2. Where should you put seams: everywhere, or at boundaries?**
At boundaries (network, disk, clock, randomness); pure logic is tested directly.

## 2
### Fake: simple and real enough

The caption: *"An in-memory implementation reads better than many stubs."* The picture adds `Gateway (your interface)` and `fake (in memory)`: `service → Gateway → fake`.

### Two ways to double a collaborator

Test: "refunding an order sends the payment gateway the right amount and marks the order refunded."

**With a mocking library (Mockito):**

```java
@Test void refundsTheGateway() {
    Orders orders = mock(Orders.class);
    PaymentGateway gateway = mock(PaymentGateway.class);
    Notifier notifier = mock(Notifier.class);
    when(orders.find("A1")).thenReturn(Optional.of(new Order("A1", "pay_9", 50_000, "asha@example.com")));
    when(gateway.refund("pay_9", 50_000)).thenReturn(RefundResult.ok("rf_1"));

    new RefundService(orders, gateway, notifier).refund("A1");

    verify(gateway).refund("pay_9", 50_000);
    verify(notifier).send("asha@example.com", "Refund issued");
}
```

**With a fake:**

```java
class FakeGateway implements PaymentGateway {
    final List<Refund> refunds = new ArrayList<>();
    public RefundResult refund(String paymentId, long paise) {
        refunds.add(new Refund(paymentId, paise));
        return RefundResult.ok("rf_" + refunds.size());
    }
}
class InMemoryOrders implements Orders {
    private final Map<String, Order> byId = new HashMap<>();
    void add(Order o) { byId.put(o.id(), o); }
    public Optional<Order> find(String id) { return Optional.ofNullable(byId.get(id)); }
}

@Test void refundsTheGateway() {
    var orders = new InMemoryOrders();  orders.add(new Order("A1", "pay_9", 50_000, "asha@example.com"));
    var gateway = new FakeGateway();
    var mailbox = new FakeNotifier();

    new RefundService(orders, gateway, mailbox).refund("A1");

    assertEquals(List.of(new Refund("pay_9", 50_000)), gateway.refunds);        // assert the OUTCOME
    assertEquals(1, mailbox.sentTo("asha@example.com").size());
}
```

Both pass today. Now see what happens over time.

### Why fakes often age better than mocks

**1. Mocks encode the implementation, fakes encode the behaviour.** A test using `verify(orders).find("A1")` fails if a refactor changes `find` to `findByIdAndTenant`, or adds a cache, though the *outcome* (money refunded) is identical. Such tests break on every refactor, which trains people to distrust or delete them. A fake only cares that the right result arrives.

**2. A mock can't tell you your mock is wrong.** `when(gateway.refund(...)).thenReturn(ok)` says what *you believe* the gateway does. If the real gateway rejects zero amounts, throws on duplicates or returns a different shape, the mock-based test stays green while production fails. A fake you maintain (and verify against the real thing, below) concentrates that knowledge in one place.

**3. Reuse.** A `FakeGateway` or `InMemoryOrders` serves hundreds of tests; each mock-based test re-declares stubbing lines (the "mock setup tax"), which grows into 30 lines of `when(...)` before the one line under test.

**4. Readability.** Fake-based tests read as a story: "given this order exists, when I refund, then the gateway received this". Mock-based tests read as a script of calls.

**5. Fewer false failures** from unexpected calls, argument-matcher mistakes (`any()` vs exact), or strictness settings.

### When mocks are the right tool

| Situation | Why a mock fits |
|---|---|
| The **interaction is the requirement** ("must send exactly one email", "must never call the gateway twice") | You're verifying a side effect that has no readable state |
| Dependency is **hard to fake** (big third-party API) and you only need one canned reply | A short stub is cheaper than a fake |
| **Verifying absence**: `verifyNoInteractions(gateway)` after a validation failure | Easy and expressive |
| Quick tests at the **edge** of the system (controller → service) | Light isolation |

Rule of thumb: **stub queries, verify commands sparingly.** Use a stub for "give me data" calls; verify only the outward-facing *commands* that are the point of the feature.

### Mockito essentials (for when you do use it)

```java
@ExtendWith(MockitoExtension.class)                 // strict stubs: unused stubbing → test fails (catches stale setup)
class RefundServiceTest {
    @Mock Orders orders;
    @Mock PaymentGateway gateway;
    @InjectMocks RefundService service;

    @Test void ... {
        when(orders.find("A1")).thenReturn(Optional.of(order));
        when(gateway.refund(any(), anyLong())).thenThrow(new GatewayTimeoutException());   // stub failure (step 3)
        doNothing().when(notifier).send(anyString(), anyString());                         // void methods
        verify(gateway, times(1)).refund("pay_9", 50_000);
        verify(gateway, never()).refund(eq("other"), anyLong());
        var captor = ArgumentCaptor.forClass(Refund.class);
        verify(repo).save(captor.capture());
        assertEquals(50_000, captor.getValue().paise());                                   // inspect what was passed
    }
}
```

Pitfalls: mocking **types you don't own** (the JDK, vendor SDKs): wrap them in your own interface first; mocking **value objects** (`Money`, records): just create real ones; **deep stubs** (`mock.getA().getB().getC()`) signal a Law-of-Demeter smell; **over-mocking** so the test verifies only the mocks (no real behaviour left); **mocking the class under test** (spies on itself).

### Keeping a fake honest: contract tests

A fake that drifts from the real thing is a lie. Write the behavioural rules as an **abstract contract test** run against *both* implementations:

```java
abstract class OrdersContract {
    abstract Orders create();

    @Test void returnsEmptyForUnknownId() { assertTrue(create().find("nope").isEmpty()); }
    @Test void findsWhatWasSaved() { var o = create(); o.save(order("A1")); assertEquals("A1", o.find("A1").orElseThrow().id()); }
}
class InMemoryOrdersTest extends OrdersContract { Orders create() { return new InMemoryOrders(); } }
class JdbcOrdersTest    extends OrdersContract { Orders create() { return new JdbcOrders(testDataSource()); } }   // real DB (step 3)
```

If the fake and the real implementation both pass the same contract, tests that use the fake are trustworthy. (The same approach: for an HTTP vendor, record real responses, or run contract tests against the vendor's sandbox on a schedule.)

### Fakes for the tricky boundaries

| Boundary | Fake |
|---|---|
| Database | In-memory repository; or a real DB in a container (step 3) |
| Message queue | An in-memory list capturing published messages |
| Clock | `Clock.fixed` / mutable clock |
| Email/SMS | A "mailbox" list |
| Remote HTTP service | WireMock or MockWebServer: a **real local HTTP server** returning scripted responses, so your HTTP client code is exercised for real |
| Object storage | An in-memory map, or MinIO/LocalStack in a container |
| Time-consuming work | Run on a direct executor |

### Reading the diagram

Three boxes: `service (under test)`, `Gateway (your interface)` and `fake (in memory)`. **The service sees only the middle box; whether the box behind it is real or in memory is invisible to it, which is what lets one test run in a millisecond.** Say which assertion would survive a refactor that changes how the service looks up orders: `verify(orders).find("A1")` or `assertEquals(refunds, gateway.refunds)`.

### What an interviewer will push on

*"Mocks or fakes?"* "I prefer fakes and stubs for queries because they test outcomes and survive refactoring, and I keep fakes honest with shared contract tests. I use mocks sparingly, for interactions that are the requirement, such as 'sends exactly one email' or 'never calls the gateway'."

*"What are the downsides of over-mocking?"* "Tests mirror the implementation, so they break on harmless refactors, and they can pass while production fails because the mock encodes my assumptions about the dependency rather than its real behaviour."

> **New words**
> - **Fake:** a working, simplified implementation for tests.
> - **Mockito:** the common Java mocking library.
> - **Verify:** assert that a call happened.
> - **Argument captor:** records the arguments passed to a mock.
> - **Strict stubs:** fail on unused stubbing.
> - **Contract test:** one test suite run against every implementation.
> - **WireMock:** a local HTTP server for scripting responses.
> - **Law of Demeter:** don't reach through chains of objects.

### Check yourself

**1. Which survives a refactor of how orders are looked up: verifying the call or asserting the end state?**
Asserting the end state.

**2. How do you stop a fake from drifting away from the real implementation?**
Run the same contract tests against both.

## 3
### Failures: make it throw

The happy path rarely hurts you. The caption: *"Timeouts and errors are the cases production will find."* The picture's last box: `real DB (integration test)`.

### Simulate what production will do

A payment provider is down 0.1% of the time; with a million refunds a year, that's a thousand failures. Each raises questions the happy-path test never asks:

- The gateway **times out**: did the money move or not? Do we retry? Could we refund twice?
- It returns a **declined** result: do we tell the customer, queue it for manual review?
- The email fails **after** the refund succeeded: do we roll back the refund (no!) or just log and retry the email?
- The database **connection drops** halfway: is the order left "half-refunded"?

Make your doubles misbehave on demand:

```java
class FlakyGateway implements PaymentGateway {
    private int failuresLeft;
    FlakyGateway(int failures) { this.failuresLeft = failures; }
    public RefundResult refund(String paymentId, long paise) {
        if (failuresLeft-- > 0) throw new GatewayTimeoutException("timeout");
        return RefundResult.ok("rf_1");
    }
}

@Test void retriesTransientTimeoutsThenSucceeds() {
    var gateway = new FlakyGateway(2);                          // fails twice, then works
    service(gateway).refund("A1");
    assertEquals(3, gateway.attempts());
}

@Test void givesUpAfterThreeFailuresAndMarksOrderForReview() {
    var gateway = new FlakyGateway(10);
    assertThrows(RefundFailedException.class, () -> service(gateway).refund("A1"));
    assertEquals(Status.NEEDS_REVIEW, orders.find("A1").orElseThrow().status());          // the system ended in a safe state
}

@Test void doesNotRefundTwiceWhenCalledTwice() {                // idempotency
    service.refund("A1"); service.refund("A1");
    assertEquals(1, gateway.refunds.size());
}

@Test void emailFailureDoesNotUndoTheRefund() {
    notifier.failNextSend();
    service.refund("A1");                                        // must not throw
    assertEquals(1, gateway.refunds.size());
    assertEquals(1, retryQueue.size());                          // email queued for retry
}
```

With Mockito: `when(gateway.refund(any(), anyLong())).thenThrow(new GatewayTimeoutException()).thenReturn(RefundResult.ok("rf"))` scripts "fail once, then succeed".

### A failure checklist

For every external call, write tests for:

| Failure | Question the test answers |
|---|---|
| **Timeout** | Is there a timeout at all? Does the caller retry safely? |
| **Exception / 5xx** | Retry with backoff? Give up after N? |
| **Slow response** | Does the thread pool or queue back up? (needs a latency-injecting fake) |
| **Malformed or unexpected response** | Does parsing fail loudly, or corrupt data? |
| **Empty result / not found** | A clear domain error, not a `NullPointerException` |
| **Duplicate delivery** | Idempotent? (messages arrive twice in real systems) |
| **Partial failure** | Is state consistent (the refund done, the email not)? |
| **Resource exhaustion** | Pool full, disk full: graceful? |
| **Concurrent calls** | Two refunds at once: still only one? |

Think of it as rehearsing the bad day on a quiet afternoon.

### Integration tests: where fakes stop

Fakes and mocks prove your logic is right *given* your assumptions about a dependency. They can't prove the assumptions. Things only a real component can check:

- Your **SQL** is valid and uses the right columns and types
- **Transactions**, isolation levels and constraints behave as you believe (a unique index really prevents the duplicate)
- **ORM mappings** (JPA/Hibernate) match the schema
- **Migrations** (Flyway/Liquibase) apply cleanly from an empty database
- **Serialisation** with the real mapper configuration
- **HTTP**: routes, status codes, JSON shape, security filters
- Real **broker** semantics (acknowledgements, redelivery)

Run the real thing in a throwaway container with **Testcontainers**:

```java
@Testcontainers
class JdbcOrdersTest extends OrdersContract {
    @Container static PostgreSQLContainer<?> pg = new PostgreSQLContainer<>("postgres:16");     // same engine and version as production

    Orders create() {
        var ds = dataSource(pg.getJdbcUrl(), pg.getUsername(), pg.getPassword());
        Flyway.configure().dataSource(ds).load().migrate();                                      // real migrations
        return new JdbcOrders(ds);
    }

    @Test void uniqueReferenceIsEnforcedByTheDatabase() {
        var orders = create();
        orders.save(order("A1", "REF-1"));
        assertThrows(DuplicateReferenceException.class, () -> orders.save(order("A2", "REF-1")));
    }
}
```

Why not use H2 or another in-memory database "to keep it fast"? Different SQL dialects, types, locking and JSON support mean tests pass on H2 and fail on Postgres, a classic false confidence. A real engine in a container starts in 2–5 seconds and can be **shared across a test class** (a static container).

Spring slices: `@DataJpaTest` (repositories + real/containerised DB), `@WebMvcTest` (controllers with mocked services), `@SpringBootTest` (the whole context: use sparingly because it's slow).

### Keep integration tests few and focused

| | Unit tests | Integration tests |
|---|---|---|
| Speed | milliseconds | seconds |
| Scope | one class's logic | a seam with a real component |
| Failure | pinpoints the line | "something in this layer" |
| Count | thousands | tens to hundreds |
| Run | every save | every push / pull request |
| Flakiness risk | low | higher (containers, ports, timing) |

Practices that keep them reliable:

1. **One real component per test** (the database, or the broker), the rest faked
2. **Isolate data:** each test creates its own rows or uses transactions that roll back; don't depend on a shared dataset or order
3. **Fresh schema from migrations** so migrations are tested too
4. **Wait on conditions**, never `sleep` (the earlier determinism lesson)
5. **Deterministic ports and clocks;** no calls to the public internet
6. **Tag them** (`@Tag("integration")`) so the fast unit stage runs separately
7. **Contract tests** (Pact) between services, so teams verify compatibility without a full environment

### End-to-end tests

A handful of tests drive the **whole deployed system** through its real entry points (HTTP, UI): a booking from search to confirmation email. They give the most confidence per test and the most pain: slow, brittle, hard to debug. Keep them to a few critical journeys and prefer to catch most bugs lower in the pyramid. In production, **observability** (logs, metrics, traces, canary releases) is the last test layer: some failures only exist at real scale.

### Test the tests

A suite is only valuable if it fails when the code breaks. Habits:

- Make the test fail first (**red**), then pass (**green**): proves it can fail
- Occasionally break the code on purpose, or use mutation testing (PIT), and check that something goes red
- Delete tests that duplicate, assert nothing, or test the mock
- Treat test code as production code: names, structure, helpers, reviews

### The whole answer, in one minute

> "I make code testable by putting narrow interfaces, which I own, at the boundaries (network, database, clock, randomness) and injecting them through constructors; pure logic is tested directly with real objects. For collaborators I prefer fakes, such as in-memory repositories, and stubs for queries, because they verify outcomes and survive refactors; I use mocks sparingly for interactions that are themselves the requirement, and I keep fakes honest with contract tests run against both fake and real implementations. I deliberately make doubles fail, with timeouts, errors, duplicates and partial failures, because that's what production will do. And I use integration tests with the real database or broker in a Testcontainers container, a smaller number than unit tests, with isolated data and migrations applied, to verify the assumptions fakes can't, such as SQL, constraints, mappings and HTTP behaviour."

### Reading the diagram

Four boxes: `service (under test)`, `Gateway (your interface)`, `fake (in memory)` and `real DB (integration test)`. **The same interface leads to two different tests: the fake for fast logic checks, the real database for the assumptions a fake can only guess; one contract suite can run against both.** Say which failure of a payment gateway you would script into the fake first, and which behaviour only the real database can prove.

### What an interviewer will push on

*"What do you test with integration tests rather than unit tests?"* "The assumptions doubles can't verify: SQL and mappings, transactions and constraints, migrations, real serialisation and HTTP behaviour. I run the actual database in a Testcontainers container, keep the tests few and isolated, and not an in-memory substitute with a different dialect."

*"How do you test failure handling?"* "I make test doubles throw or time out on demand, like a gateway failing twice then succeeding, and assert the system's end state: retries are bounded, no duplicate side effects, and data is consistent or flagged for review."

> **New words**
> - **Integration test:** checks your code with a real component.
> - **Testcontainers:** runs real services in disposable containers.
> - **Spring test slices:** `@DataJpaTest`, `@WebMvcTest`.
> - **Idempotent:** repeating gives the same result as doing it once.
> - **End-to-end test:** drives the whole deployed system.
> - **Contract test (Pact):** verifies a service's agreement with its clients.
> - **Red–green:** watch a test fail, then pass.
> - **Partial failure:** some steps succeed and others fail.

### Check yourself

**1. Why prefer Postgres in a container to H2 for repository tests?**
H2 differs in SQL dialect, types and locking, so tests can pass there and fail on production Postgres.

**2. What should a test assert after the gateway fails three times?**
That the system ended in a safe, consistent state, for example the order marked for review and no duplicate refund.
