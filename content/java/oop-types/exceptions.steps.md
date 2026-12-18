## 1
### Throw: fail where it happens

Imagine a **courier delivery** that can't be completed because the address doesn't exist. A bad courier says nothing and brings the parcel back after a week. A good one calls the sender immediately: "Flat 4B doesn't exist at this address; here's the street and the time I tried". The sooner and clearer the report, the sooner it gets fixed. An **exception** is Java's way of reporting that something went wrong *right where it happened*, with enough information to act on.

The caption: *"The exception carries a message, a type and the stack."* The picture shows one box: `call (fails)`.

### What an exception is

When code can't continue normally, it **throws** an exception object. Normal execution stops, and the JVM **unwinds the call stack** frame by frame looking for a matching `catch`.

```java
static int parseQuantity(String text) {
    if (text == null || text.isBlank())
        throw new IllegalArgumentException("quantity is required");
    return Integer.parseInt(text);                      // may throw NumberFormatException
}

try {
    int qty = parseQuantity(input);
    place(qty);
} catch (NumberFormatException e) {
    System.out.println("Not a number: " + input);
} catch (IllegalArgumentException e) {
    System.out.println(e.getMessage());
} finally {
    audit("attempted order");                            // runs whether or not an exception happened
}
```

Mechanics:

- `throw` creates the flow break; `catch` handles it; `finally` always runs (even on return or exception)
- Catch blocks are tried **top to bottom**; put specific types before general ones (the compiler rejects an unreachable catch)
- An uncaught exception terminates the thread, printing the stack trace
- Multi-catch: `catch (IOException | SQLException e)`

### What a Throwable carries

| Part | Meaning | Use |
|---|---|---|
| **Type** (class) | What kind of problem | Callers decide how to react |
| **Message** | Human-readable description | Logs, support |
| **Stack trace** | The chain of method calls at the moment of creation | Find where it happened |
| **Cause** | Another exception that triggered this one | Root-cause chains (next step) |
| **Suppressed** | Exceptions from `close()` while another was propagating | try-with-resources |

A stack trace reads **top to bottom: innermost first**:

```
java.lang.IllegalArgumentException: quantity is required
    at shop.Orders.parseQuantity(Orders.java:12)       ← where it was thrown
    at shop.Orders.place(Orders.java:30)
    at shop.Api.handle(Api.java:51)                    ← who called it
```

Creating the stack trace costs microseconds (it walks the stack), so don't use exceptions for ordinary control flow in hot loops (throwing 100,000 per second is measurable).

### The hierarchy

```
Throwable
 ├── Error                  → JVM-level problems you shouldn't catch: OutOfMemoryError, StackOverflowError
 └── Exception
      ├── (checked) IOException, SQLException, TimeoutException, ...   ← must be declared or caught
      └── RuntimeException   (unchecked)
           ├── IllegalArgumentException, IllegalStateException
           ├── NullPointerException, IndexOutOfBoundsException, ClassCastException
           └── UnsupportedOperationException, ArithmeticException, ...
```

### Checked versus unchecked

- **Checked** exceptions (`Exception` but not `RuntimeException`): the **compiler forces** you to catch or declare (`throws`). The idea: recoverable conditions callers should plan for (a file might be missing)
- **Unchecked** exceptions (`RuntimeException` and `Error`): no declaration needed. For **programming errors** (bugs: null where it shouldn't be, bad argument) and failures callers can't meaningfully recover from

```java
void readConfig(Path p) throws IOException { ... }          // callers must handle or pass it up
```

The debate: checked exceptions make some APIs noisy (every layer declares `throws`), do not combine with lambdas/streams (functional interfaces don't declare them), and invite empty catch blocks. Most modern libraries and frameworks (Spring, Hibernate) use **unchecked** exceptions throughout. A practical stance:

| Use | When |
|---|---|
| **Unchecked** (`RuntimeException` subclass) | Programming errors, precondition violations, and most domain failures in application code |
| **Checked** | A narrow, deliberate case where **every caller can realistically recover** and you want the compiler to insist (e.g. a low-level library's I/O) |

### Choose the right type

| Situation | Throw |
|---|---|
| Bad argument | `IllegalArgumentException` |
| Wrong object state for this call | `IllegalStateException` |
| Null where not allowed | `NullPointerException` (via `Objects.requireNonNull`) |
| Index/range | `IndexOutOfBoundsException` |
| Not supported | `UnsupportedOperationException` |
| Business rule | A custom exception: `InsufficientFundsException extends RuntimeException` |
| Not found | `NoSuchElementException`, or a custom `OrderNotFoundException` |

### Fail early, fail fast

Check arguments at the **top** of a method and throw immediately with a message containing the offending value. A late failure surfaces far from the cause:

```java
// vague: fails deep inside with a confusing NPE or silently wrong output
// clear:
if (qty <= 0) throw new IllegalArgumentException("qty must be positive but was " + qty);
```

Good messages answer: **what was wrong, with which value, and what was expected.** Include identifiers (order id, user id) that help someone search the logs, but never secrets, passwords, tokens or full personal data.

### Custom exceptions

```java
public class InsufficientFundsException extends RuntimeException {
    private final long available, requested;
    public InsufficientFundsException(long available, long requested) {
        super("balance " + available + " is less than requested " + requested);
        this.available = available; this.requested = requested;
    }
    public long shortfall() { return requested - available; }       // data a handler can use
}
```

Add fields only if a caller can act on them. A small, meaningful family (`OrderException` base with a few subtypes) beats dozens of micro-classes.

### Things never to do

- **Swallow:** `catch (Exception e) {}`, which hides bugs forever
- **Catch `Throwable`/`Error`** (you can't recover from `OutOfMemoryError` reliably)
- **Use exceptions for ordinary flow** (e.g. loop until `ArrayIndexOutOfBounds`)
- **Return `null` or a magic code instead** when failure should be loud
- **Throw `Exception`/`RuntimeException` itself:** it tells callers nothing

### Reading the diagram

One box: `call (fails)`. **The failure starts here, inside the innermost call, and carries a type, a message and the stack from this point.** Say which exception type you'd throw when `qty` is negative, and what the message should contain.

### What an interviewer will push on

*"Checked versus unchecked exceptions?"* "Checked ones must be declared or caught, meant for recoverable conditions; unchecked ones extend `RuntimeException` and signal programming errors or failures callers can't sensibly handle. Many modern codebases use unchecked exceptions almost exclusively because checked ones clutter signatures and don't work with lambdas."

*"What makes a good exception message?"* "It states what failed, includes the offending values and identifiers, and what was expected, without leaking secrets, so the person reading the log can diagnose it without re-running."

> **New words**
> - **Exception:** an object signalling a failure, thrown to the caller.
> - **Stack unwinding:** removing frames while looking for a handler.
> - **Checked / unchecked:** compiler-enforced or not.
> - **`finally`:** a block that runs regardless of exceptions.
> - **Stack trace:** the list of calls active when the exception was created.
> - **Fail fast:** detect and report problems at the earliest point.
> - **Precondition:** a condition that must hold before a call.

### Check yourself

**1. Which exception for a method called at the wrong time for the object's state?**
`IllegalStateException`.

**2. Why is `catch (Exception e) {}` harmful?**
It silently discards the failure, hiding bugs and leaving the program in an unknown state.

## 2
### Wrap: add context

The caption: *"Translate low-level errors into your domain's, keeping the cause."* The picture adds `exception (with cause)` and `boundary (handles once)`: `call → exception → boundary`.

### Why wrap

A low-level failure rarely means anything to the layer above:

```
SQLException: ORA-00001: unique constraint (SHOP.UK_ORDER_REF) violated
```

The web layer shouldn't know about SQL, and the user certainly shouldn't see it. At each layer boundary, **translate** into the language of that layer:

```java
public Order placeOrder(NewOrder req) {
    try {
        return repository.save(req.toEntity());
    } catch (SQLIntegrityConstraintViolationException e) {
        throw new DuplicateOrderException("order " + req.reference() + " already exists", e);   // cause kept
    } catch (SQLException e) {
        throw new OrderStorageException("could not save order " + req.reference(), e);
    }
}
```

Two things happened: the new exception **speaks the domain** (`DuplicateOrderException`) so callers can react meaningfully (return HTTP 409), and the original is attached as the **cause** (the second constructor argument), so the log shows the full chain:

```
DuplicateOrderException: order R-1042 already exists
    at shop.OrderService.placeOrder(OrderService.java:44)
    ...
Caused by: java.sql.SQLIntegrityConstraintViolationException: unique constraint violated
    at oracle.jdbc.driver....
```

**Always pass the cause.** `new MyException("failed")` without `e` loses the root, leaving the on-call engineer with a message and no clue why. (`e.getMessage()` alone as the new message also loses the stack.)

### Three tools for context

1. **Wrap with a new type** (above): crossing a layer boundary
2. **Add context to the message**: *what were we doing, with which ids:* `"loading user " + id + " for order " + orderId`
3. **Add suppressed/extra details** with `addSuppressed`, or structured logging fields

### Rethrow patterns

```java
catch (IOException e) {
    throw new UncheckedIOException("reading " + path, e);      // JDK wrapper for checked IO → unchecked
}

catch (Exception e) {
    log.error("failed processing {}", id, e);                    // log...
    throw e;                                                      // ...and rethrow: DON'T do both (see next step)
}
```

Precise rethrow: `catch (Exception e) { throw e; }` can still declare only the checked exceptions the `try` actually throws (Java 7+).

### try-with-resources: safe cleanup

Resources such as files, sockets, database connections and streams must be **closed**, even when an exception happens. The old way was error-prone:

```java
BufferedReader r = null;
try {
    r = new BufferedReader(new FileReader(path));
    return r.readLine();
} finally {
    if (r != null) r.close();         // close() can itself throw and hide the original exception
}
```

Modern way: any `AutoCloseable` in the `try (...)` header is closed automatically, in reverse order, after the block:

```java
try (var reader = Files.newBufferedReader(path);
     var writer = Files.newBufferedWriter(out)) {
    String line;
    while ((line = reader.readLine()) != null) writer.write(line.toUpperCase() + "\n");
}   // writer closed first, then reader, even if an exception was thrown
```

If the body throws and `close()` also throws, the body's exception is the main one and the `close()` failure is attached as a **suppressed** exception (`e.getSuppressed()`), so nothing is lost. Make your own resources implement `AutoCloseable`, and make `close()` idempotent.

Leaks of unclosed resources cause real outages: a connection pool of 20 exhausted by a code path that forgets to close, a process out of file descriptors ("Too many open files"). Always use try-with-resources for anything closeable.

### Other cleanup traps

- `finally` that **returns** or throws **overrides** the earlier exception or return: never `return` in `finally`
- `finally` isn't run if the JVM exits (`System.exit`) or the thread is killed
- A `finally` doing work that can throw hides the original; keep it minimal
- Locks: `lock.lock(); try { ... } finally { lock.unlock(); }`: the lock must be acquired **before** the `try`

### Exceptions and threads, lambdas, async

- An exception in a thread doesn't reach the starting thread; set an `UncaughtExceptionHandler`, or collect via `Future.get()` (wraps it in `ExecutionException`: unwrap with `getCause()`)
- In `CompletableFuture` chains, failures propagate through `exceptionally`/`handle`
- Lambdas for functional interfaces can't throw checked exceptions: wrap them or use a helper
- In `@Async` Spring methods or scheduled tasks, an exception may be swallowed if not logged

### Preserve the root cause when logging

```java
log.error("could not place order {}", ref, e);        // the exception is the LAST argument → stack trace printed
log.error("could not place order " + ref + ": " + e.getMessage());   // loses the stack trace: avoid
```

### The `Optional` / result alternative for expected absence

An absent value isn't always exceptional. `Optional<User> findById(id)` for "might not exist" (callers can handle), and exceptions for "this should exist and doesn't" (`getById` throws `UserNotFoundException`). Choose by whether absence is **expected** in normal use.

### Reading the diagram

Three boxes: `call (fails)`, `exception (with cause)` and `boundary (handles once)`. **The middle box holds the translated exception, with the original wrapped inside it: the chain of causes is what the boundary will log.** Say what the "Caused by" line in the log would show for a failed database save.

### What an interviewer will push on

*"How should you rethrow exceptions between layers?"* "Translate low-level exceptions into the layer's domain exceptions and always pass the original as the cause, so callers get meaningful types and the log keeps the full chain. I don't swallow exceptions and I don't lose stack traces by only using `getMessage`."

*"What does try-with-resources give you?"* "Automatic closing of `AutoCloseable` resources in reverse order whether or not an exception occurs, and if both the body and `close` fail, the close failure is recorded as suppressed rather than hiding the original."

> **New words**
> - **Cause:** the underlying exception inside a wrapper.
> - **Wrapping / translating:** converting an exception to a layer-appropriate type.
> - **try-with-resources:** syntax for auto-closing resources.
> - **`AutoCloseable`:** an interface for closeable resources.
> - **Suppressed exception:** a secondary exception attached to the primary.
> - **Resource leak:** failing to release a resource.
> - **`ExecutionException`:** wrapper from `Future.get()`.

### Check yourself

**1. Why pass the original exception as the cause when wrapping?**
So the full chain, including the root error and its stack trace, appears in logs.

**2. What does try-with-resources do if `close()` throws while the body already threw?**
The body's exception propagates and the close failure is attached to it as suppressed.

## 3
### Handle: one place

The last discipline: *who* deals with the exception. The caption: *"A boundary logs it once and turns it into a response."* The picture adds `response (clear error)`.

### The anti-pattern: log and rethrow at every layer

```java
// repository
catch (SQLException e) { log.error("db failed", e); throw new StorageException(e); }
// service
catch (StorageException e) { log.error("storage failed", e); throw new OrderException(e); }
// controller
catch (OrderException e) { log.error("order failed", e); return error(500); }
```

One incident produces **three** log entries with three full stack traces. During an outage, with thousands per minute, the log is a wall of duplicates, alerting counts triple, and the on-call engineer can't tell how many failures actually happened. Worse, each layer logs *without* the context of the others.

### The rule

> **Handle an exception once, at the boundary that can do something about it.** Elsewhere, either let it propagate or wrap it with context and rethrow. **Don't log and rethrow.**

Handling means: log it once with full context, and **convert it into the right outcome** for the caller:

| Boundary | Handles by |
|---|---|
| HTTP controller / global handler | Map to a status code and a clear error body |
| Message consumer | Retry, send to a dead-letter queue, or acknowledge |
| Scheduled job | Log, record failure metric, continue to the next run |
| Thread entry point | Log; don't let the thread die silently |
| `main` | Print and exit non-zero |

### A global handler in Spring

```java
@RestControllerAdvice
class ApiErrors {
    @ExceptionHandler(OrderNotFoundException.class)
    ResponseEntity<Problem> notFound(OrderNotFoundException e) {
        return ResponseEntity.status(404).body(new Problem("order_not_found", e.getMessage()));
    }
    @ExceptionHandler(DuplicateOrderException.class)
    ResponseEntity<Problem> conflict(DuplicateOrderException e) {
        return ResponseEntity.status(409).body(new Problem("duplicate_order", e.getMessage()));
    }
    @ExceptionHandler(Exception.class)
    ResponseEntity<Problem> unexpected(Exception e, HttpServletRequest req) {
        String id = UUID.randomUUID().toString();
        log.error("unhandled error {} on {} {}", id, req.getMethod(), req.getRequestURI(), e);   // logged once, with stack
        return ResponseEntity.status(500).body(new Problem("internal_error", "Something went wrong. Reference: " + id));
    }
}
record Problem(String code, String message) {}
```

Notice:

- **Expected domain errors** map to 4xx with a stable machine-readable `code` and a helpful message
- **Unexpected errors** become a generic 500 to the client (never a stack trace or SQL text, which leaks internals and invites attackers) with a **correlation id** the support team can search for in the logs
- The log line carries the stack trace once

The standard error body format is **RFC 9457 Problem Details** (`application/problem+json`: `type`, `title`, `status`, `detail`, `instance`), which Spring 6 supports natively (`ProblemDetail`).

### Status code guide

| Code | Meaning | Example |
|---|---|---|
| 400 | Client sent something malformed | Missing field, bad JSON |
| 401 / 403 | Not authenticated / not allowed | |
| 404 | Not found | |
| 409 | Conflict with current state | Duplicate, version mismatch |
| 422 | Valid syntax but business rule violated | |
| 429 | Rate limited (with `Retry-After`) | |
| 500 | Our bug / unexpected failure | |
| 502 / 503 / 504 | Dependency failed / overloaded / timed out | |

### What the on-call engineer needs

The person paged at 3 a.m. should find, in **one** log entry:

1. **What** failed (operation, entity ids)
2. **Where** (stack trace; the "Caused by" chain)
3. **Context** (request id, user id/tenant, input shape; not secrets)
4. **Impact** (did we retry? was any data changed?)

Use **structured logging** (JSON with fields) and a **correlation id** (the MDC in Logback) that flows through all layers and across services, so one search shows the whole story. Count exceptions by type as **metrics**, and alert on rates, not individual lines.

### Retries and exception types

Exception type guides retry decisions:

| Failure | Retry? |
|---|---|
| Validation error (400) | No: it'll fail again |
| Timeout, connection reset, 503 | Yes, with back-off and a limit, **if the operation is idempotent** |
| Deadlock / serialisation failure in a DB | Yes, retry the transaction |
| Constraint violation | No |
| Programming bug (NPE) | No: fix it |

Marking exceptions as *transient* versus *permanent* (a base class or interface) lets a retry policy apply uniformly. The resilience lessons later expand on this.

### Logging levels

- **ERROR:** an operation failed and needs attention (unexpected failures)
- **WARN:** something odd, handled (a retry succeeded, an expected rejection at unusual rates)
- **INFO:** business milestones
- **DEBUG/TRACE:** diagnostics

Expected business errors (user typed a bad coupon) are **not** errors in the log sense: log at INFO/DEBUG or just count them. A log full of ERROR lines that nobody acts on trains people to ignore the log.

### Never leak

Don't return or log: stack traces to clients, SQL, file paths, internal hostnames, secrets, tokens, full card or Aadhaar numbers, passwords. Redact or hash identifiers in logs where regulations (DPDP Act, GDPR) apply.

### Testing error paths

```java
@Test void duplicateOrderReturns409() {
    given(service.place(any())).willThrow(new DuplicateOrderException("R-1", new RuntimeException()));
    mvc.perform(post("/orders").content(json))
       .andExpect(status().isConflict())
       .andExpect(jsonPath("$.code").value("duplicate_order"));
}
@Test void unexpectedErrorHidesDetails() {
    given(service.place(any())).willThrow(new IllegalStateException("db password is hunter2"));
    mvc.perform(post("/orders").content(json))
       .andExpect(status().isInternalServerError())
       .andExpect(content().string(not(containsString("hunter2"))));
}
```

Most production outages are in error paths that were never exercised. Test them.

### The whole answer, in one minute

> "I fail where the problem happens, throwing a specific exception with a message that names the values involved. At layer boundaries I translate low-level errors into domain exceptions, always keeping the original as the cause, and I use try-with-resources so connections and files are closed even on failure. Then I handle each exception exactly once, at a boundary such as a global controller advice: log it once with the stack and a correlation id, and turn it into a clear response, a 4xx with a stable code for expected domain errors and a generic 500 with a reference id for unexpected ones, never leaking internals. I prefer unchecked exceptions, I never swallow them or log-and-rethrow at every layer, and I let the exception type guide retries."

### Reading the diagram

Four boxes: `call (fails)`, `exception (with cause)`, `boundary (handles once)` and `response (clear error)`. **Between the first and the third box nobody logs; the boundary alone writes the log line and chooses the response.** Say what the client receives, and what the log contains, for an unexpected `NullPointerException`.

### What an interviewer will push on

*"Where should exceptions be logged?"* "Once, at the boundary that handles them, such as a global exception handler, with full context and stack trace. Intermediate layers wrap with context and rethrow without logging, otherwise one failure produces duplicate noisy entries."

*"What do you return to the client on an unexpected exception?"* "A generic 500 with a correlation id and no internals, while the server log contains the stack trace and the same id, so support can find it without exposing details."

> **New words**
> - **Boundary:** the layer where an error is finally handled.
> - **Global exception handler:** central mapping of exceptions to responses.
> - **Correlation id:** an id tying together all log lines of one request.
> - **Problem Details (RFC 9457):** a standard JSON error format.
> - **Structured logging:** logs as key–value fields, not free text.
> - **Transient / permanent failure:** may succeed on retry / won't.
> - **MDC:** per-thread logging context in SLF4J/Logback.
> - **Idempotent:** safe to repeat.

### Check yourself

**1. Why not log at every layer before rethrowing?**
One failure creates many duplicate log entries, inflating noise and counts; log once where it's handled.

**2. What should a 500 response body contain?**
A generic message and a reference id, but no stack trace, SQL or other internals.
