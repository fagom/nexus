## 1
### Declare: constraints on records

Think of the **entry gate of a metro station**. It doesn't ask the passenger to prove they're a good person; it checks a few plain rules: valid ticket, not expired, correct station, and it stops anyone who fails before they reach the platform. **Validation** is that gate for your API: a short list of rules checked at the entrance, so the rest of the application can assume everyone inside holds a valid ticket.

The caption: *"`@NotBlank`, `@Min`, `@Size` describe what is allowed."* The picture shows one box: `input (untrusted)`.

### Why validate at the edge

Every request body, query parameter, message and file arriving from outside is **untrusted** (the serialisation lesson). Parsing checks only *syntax and types*: it happily accepts `{"qty": -5, "email": "not-an-email", "name": ""}`. Without checks, bad data travels deep before something fails, producing `NullPointerException`s, database constraint errors with ugly messages, or worse, **silently corrupt data**: a negative quantity that credits an account, a 10 MB "name" that bloats a table.

Validating at the boundary gives:

1. **Early, specific failures** ("quantity must be at least 1") rather than late, vague ones
2. **Protection** for the database and downstream services
3. **A trusted interior:** services needn't re-check everything
4. **Security:** limits on size and shape blunt injection, abuse and denial of service

### Bean Validation (Jakarta Validation)

A standard (`jakarta.validation`, implemented by Hibernate Validator) lets you **declare** rules as annotations on the data class:

```java
public record CreateOrderRequest(
        @NotNull @Positive Long customerId,

        @NotEmpty @Size(max = 50) List<@Valid ItemRequest> items,

        @Size(max = 20) @Pattern(regexp = "[A-Z0-9-]*") String couponCode,

        @Email @Size(max = 254) String notifyEmail,

        @FutureOrPresent LocalDate deliveryDate) {}

public record ItemRequest(
        @NotBlank @Size(max = 40) String sku,
        @Min(1) @Max(100) int qty,
        @DecimalMin("0.00") BigDecimal unitPrice) {}
```

Rules live **next to the data they describe**, readable at a glance, and are reused wherever the type is validated.

The common constraints:

| Annotation | Meaning |
|---|---|
| `@NotNull` | Not null (but may be empty) |
| `@NotEmpty` | Not null and not empty (strings, collections, maps, arrays) |
| `@NotBlank` | Strings: not null and contains a non-whitespace character |
| `@Size(min, max)` | Length of a string or size of a collection |
| `@Min`, `@Max`, `@Positive`, `@PositiveOrZero`, `@Negative` | Numeric bounds |
| `@DecimalMin`, `@DecimalMax`, `@Digits(integer, fraction)` | Decimal ranges and precision |
| `@Pattern(regexp)` | Matches a regex (keep simple; beware catastrophic backtracking) |
| `@Email` | Looks like an email (loose; real verification needs a confirmation email) |
| `@Past`, `@Future`, `@PastOrPresent`, `@FutureOrPresent` | Dates and times |
| `@AssertTrue` | A boolean method/field must be true (cross-field rules) |
| `@Valid` | **Descend into** a nested object or each element of a collection |

`@NotNull` versus `@NotEmpty` versus `@NotBlank` is a classic interview detail: `""` passes `@NotNull`, fails `@NotEmpty`; `"   "` passes `@NotEmpty`, fails `@NotBlank`.

`@Valid` on a nested object or `List<@Valid ItemRequest>` is required for the nested constraints to run: forgetting it is the most common reason "validation doesn't work".

### Custom constraints

When the standard set isn't enough:

```java
@Target({FIELD, PARAMETER, RECORD_COMPONENT}) @Retention(RUNTIME)
@Constraint(validatedBy = IndianMobileValidator.class)
public @interface IndianMobile { String message() default "must be a 10-digit Indian mobile number"; Class<?>[] groups() default {}; Class<? extends Payload>[] payload() default {}; }

class IndianMobileValidator implements ConstraintValidator<IndianMobile, String> {
    private static final Pattern P = Pattern.compile("[6-9][0-9]{9}");
    public boolean isValid(String v, ConstraintValidatorContext ctx) { return v == null || P.matcher(v).matches(); }     // null is @NotNull's job
}
```

Cross-field rules (end date after start date): a class-level constraint, or an `@AssertTrue` method:

```java
public record DateRange(LocalDate from, LocalDate to) {
    @AssertTrue(message = "'to' must not be before 'from'") public boolean isOrdered() { return from == null || to == null || !to.isBefore(from); }
}
```

### Syntax versus meaning versus business rules

Three layers of checking, in different places:

| Layer | Examples | Where |
|---|---|---|
| **Syntax / shape** | Valid JSON, required fields, types | Jackson / deserialisation |
| **Field-level semantics** | Length, range, format, non-blank | **Bean Validation** at the controller |
| **Business rules** | "Customer has credit", "SKU exists and is in stock", "coupon not already used", "order not already shipped" | **Service layer**, using data; throw domain exceptions |

Don't push database-dependent rules into annotations (a `@UniqueEmail` that queries the DB races with concurrent requests: two requests both pass the check; **the real guarantee is a unique database constraint**, with the violation translated into a 409). Validation annotations are *fast, stateless, local* checks.

### Allow-lists and limits (security habits)

- **Bound everything:** string lengths, collection sizes, numeric ranges, request body size, nesting depth. Unbounded input is a denial-of-service and storage-bloat risk
- **Prefer allow-lists to block-lists:** accept `[A-Za-z0-9 .'-]` for names rather than trying to ban `<script>`
- **Normalise before comparing:** trim, Unicode-normalise (NFC), lower-case emails
- **Never trust client-computed fields:** totals, discounts, user ids, roles: recompute or look up server-side
- **Validate files** by content type *and* magic bytes, with size limits
- Validation **doesn't replace** output encoding or parameterised queries (SQL injection, XSS are different layers)

### Reading the diagram

One box: `input (untrusted)`. **The box carries the word untrusted deliberately: nothing arriving through it has been checked yet, and the next boxes are the checkpoints it must pass before reaching business code.** Say which of `@NotNull`, `@NotEmpty` and `@NotBlank` rejects the string `"   "`.

### What an interviewer will push on

*"How do you validate input in Spring?"* "I declare Bean Validation constraints on request records, `@NotBlank`, `@Size`, `@Min`, `@Valid` for nested objects, and trigger them with `@Valid` on the controller parameter; business rules that need data go in the service, and uniqueness is guaranteed by a database constraint rather than a validator."

*"Difference between `@NotNull`, `@NotEmpty` and `@NotBlank`?"* "`@NotNull` rejects only null; `@NotEmpty` also rejects empty strings or collections; `@NotBlank` also rejects strings of only whitespace."

> **New words**
> - **Bean Validation:** the standard constraint-annotation framework.
> - **Constraint:** a rule such as `@Size(max = 40)`.
> - **`@Valid`:** cascades validation into nested objects.
> - **Custom constraint:** your own annotation and validator.
> - **Allow-list:** accepting only known-good values.
> - **Business rule:** a domain check needing data or context.
> - **Hibernate Validator:** the reference implementation.
> - **Normalisation:** converting input to a canonical form.

### Check yourself

**1. Which annotation do you need for constraints on items inside a list to run?**
`@Valid` on the element type, for example `List<@Valid ItemRequest>`.

**2. Why is a `@UniqueEmail` validator not enough to prevent duplicates?**
Two concurrent requests can both pass the check; only a database unique constraint is race-free.

## 2
### Enforce: `@Valid`

The caption: *"The framework rejects before your method runs."* The picture adds `validation (constraints)` and `advice (one place)`: `input → validation → advice`.

### Triggering validation

Constraints are only descriptions until something checks them. In Spring MVC, add **`@Valid`** (or `@Validated`) to the parameter:

```java
@PostMapping("/orders")
ResponseEntity<OrderResponse> create(@Valid @RequestBody CreateOrderRequest req) {
    // reaching this line means req satisfied every constraint
    ...
}
```

Sequence:

```
HTTP body → Jackson builds CreateOrderRequest → Validator checks constraints
    ├─ all pass  → your method runs
    └─ any fail  → MethodArgumentNotValidException thrown BEFORE your method runs → error handler → 400
```

Your controller body never sees invalid input, which is the point.

### Other places validation applies

| Where | How |
|---|---|
| **Query / path parameters** | `@Validated` on the controller class, constraints on parameters: `get(@PathVariable @Positive long id, @RequestParam @Max(100) int size)` → `ConstraintViolationException` (handle it too) |
| **Service method arguments** | `@Validated` on the service class + constraints on parameters (method validation) |
| **Configuration properties** | `@Validated` (the configuration lesson) |
| **JPA entities** | Validated on persist (a last line of defence; the DB has its own constraints) |
| **Messages from queues** | Validate manually with `Validator` injected: `validator.validate(msg)` |
| **Groups** | `@Validated(OnCreate.class)` to apply different rules for create versus update |

```java
@Validated
@RestController
class ReportController {
    @GetMapping("/reports")
    List<ReportRow> rows(@RequestParam @Min(1) @Max(1000) int limit, @RequestParam @Pattern(regexp = "\\d{4}-\\d{2}") String month) { ... }
}
```

Programmatic use (outside the web layer):

```java
Set<ConstraintViolation<CreateOrderRequest>> violations = validator.validate(request);
if (!violations.isEmpty()) throw new ConstraintViolationException(violations);
```

### Fail-fast versus collect-all

By default Hibernate Validator **collects every violation**, so the client sees all the problems at once (better than fixing and resubmitting five times). `hibernate.validator.fail_fast=true` stops at the first, which is cheaper for hot paths and for attackers' garbage input. For API-facing endpoints, collecting is friendlier; both are valid, but cap the number of errors reported.

### One place for errors: `@RestControllerAdvice`

A framework exception is thrown from deep inside Spring; you don't want a try/catch in every controller. A **global exception handler** converts exceptions to responses in one place:

```java
@RestControllerAdvice
class ApiExceptionHandler {

    @ExceptionHandler(MethodArgumentNotValidException.class)
    ResponseEntity<ProblemDetail> onInvalidBody(MethodArgumentNotValidException ex) {
        ProblemDetail pd = ProblemDetail.forStatusAndDetail(HttpStatus.BAD_REQUEST, "One or more fields are invalid.");
        pd.setTitle("Validation failed");
        pd.setProperty("errors", ex.getBindingResult().getFieldErrors().stream()
                .map(fe -> Map.of("field", fe.getField(), "message", String.valueOf(fe.getDefaultMessage())))
                .toList());
        return ResponseEntity.badRequest().body(pd);
    }

    @ExceptionHandler(ConstraintViolationException.class)           // @RequestParam / @PathVariable violations
    ProblemDetail onParamViolations(ConstraintViolationException ex) { ... }

    @ExceptionHandler(HttpMessageNotReadableException.class)         // malformed JSON, wrong types
    ProblemDetail onUnreadable(HttpMessageNotReadableException ex) {
        return ProblemDetail.forStatusAndDetail(HttpStatus.BAD_REQUEST, "Request body is not valid JSON or has a wrong type.");
    }

    @ExceptionHandler(OrderNotFoundException.class)
    ProblemDetail onNotFound(OrderNotFoundException ex) { return ProblemDetail.forStatusAndDetail(HttpStatus.NOT_FOUND, ex.getMessage()); }

    @ExceptionHandler(DuplicateOrderException.class)
    ProblemDetail onDuplicate(DuplicateOrderException ex) { return ProblemDetail.forStatusAndDetail(HttpStatus.CONFLICT, ex.getMessage()); }

    @ExceptionHandler(Exception.class)                                // the safety net
    ProblemDetail onUnexpected(Exception ex, HttpServletRequest req) {
        String id = UUID.randomUUID().toString();
        log.error("unhandled error {} {} {}", id, req.getMethod(), req.getRequestURI(), ex);    // logged ONCE, with stack
        return ProblemDetail.forStatusAndDetail(HttpStatus.INTERNAL_SERVER_ERROR, "Something went wrong. Reference: " + id);
    }
}
```

This is the "handle once, at the boundary" principle from the exceptions lesson, now concrete. Enable Spring's built-in RFC 9457 handling for standard exceptions with `spring.mvc.problemdetails.enabled=true`, and extend `ResponseEntityExceptionHandler` to customise the rest.

### Order and specificity

`@ExceptionHandler` methods match the **most specific exception type**; `Exception.class` is the fallback. Handlers can be scoped to particular controllers (`@RestControllerAdvice(basePackages = ...)`) or ordered with `@Order`. In the filter layer (security, rate limiting), errors happen *before* MVC and need their own handling (an `AuthenticationEntryPoint`, `AccessDeniedHandler`), so make sure they return the same error shape.

### Testing the edge

```java
@WebMvcTest(OrderController.class)
class OrderValidationTest {
    @Autowired MockMvc mvc;
    @MockitoBean OrderService service;

    @Test void rejectsEmptyItemsAndBadEmail() throws Exception {
        mvc.perform(post("/orders").contentType(APPLICATION_JSON).content("""
                {"customerId": 12, "items": [], "notifyEmail": "nope"}"""))
           .andExpect(status().isBadRequest())
           .andExpect(jsonPath("$.errors[?(@.field=='items')]").exists())
           .andExpect(jsonPath("$.errors[?(@.field=='notifyEmail')]").exists());
        verifyNoInteractions(service);                                   // the service was never called
    }
}
```

`verifyNoInteractions` proves the framework rejected the request before business code ran.

### Reading the diagram

Three boxes: `input (untrusted)`, `validation (constraints)` and `advice (one place)`. **The input passes the validation gate, and any failure is routed to the single advice box that turns the exception into a response: controllers contain neither the checks nor the error formatting.** Say what status the client sees when a required field is missing and whether your controller method ran.

### What an interviewer will push on

*"How does `@Valid` work?"* "After Jackson builds the argument, Spring runs the Bean Validation validator on it; on violations it throws `MethodArgumentNotValidException` before the controller method executes, and a `@RestControllerAdvice` maps that to a 400 response."

*"Where do you put error handling?"* "In one `@RestControllerAdvice` that maps known exceptions, validation, not found, conflict, to specific status codes and a consistent body, with a catch-all that logs once with a reference id and returns a generic 500."

> **New words**
> - **`@Valid` / `@Validated`:** trigger validation on a parameter or class.
> - **`MethodArgumentNotValidException`:** thrown when a request body fails validation.
> - **`@RestControllerAdvice`:** global exception handling for controllers.
> - **`@ExceptionHandler`:** maps an exception type to a response.
> - **`ProblemDetail`:** Spring's RFC 9457 error object.
> - **Fail-fast validation:** stop at the first violation.
> - **Validation groups:** different rules for different operations.
> - **`AuthenticationEntryPoint`:** responds to unauthenticated filter-level requests.

### Check yourself

**1. When does the controller method run relative to validation?**
Only after validation passes; failures throw before the method executes.

**2. Why handle exceptions in one advice instead of each controller?**
Consistency and no duplication: one place maps exceptions to status codes and a uniform error body.

## 3
### Explain: field by field

The caption: *"Tell the client what to fix, nothing about your internals."* The picture's last box: `problem (400 with fields)`.

### Errors are a user interface for developers

The person reading an error might be a mobile developer at 11 p.m., a partner's integration engineer, or your own front-end. A good error answers three questions: **what went wrong, where, and what to do about it.**

Bad:

```
HTTP 500
{"timestamp":"2026-12-18T10:42:11","status":500,"error":"Internal Server Error","trace":"org.hibernate.exception.ConstraintViolationException: could not execute statement; SQL [n/a]; constraint [uk_orders_ref]; ... at com.shop.orders.JdbcOrders.save(JdbcOrders.java:88)..."}
```

It leaks **table and constraint names, class names and a stack trace** (an attacker's map of your system), tells the client nothing actionable, and uses the wrong status (this is a duplicate: 409).

Good:

```
HTTP 400 Bad Request
Content-Type: application/problem+json
{
  "type": "https://api.shop.example/problems/validation-failed",
  "title": "Validation failed",
  "status": 400,
  "detail": "2 fields are invalid.",
  "instance": "/orders",
  "traceId": "9f3c2b7a41d84e1c",
  "errors": [
    { "field": "items",       "code": "NotEmpty", "message": "must contain at least one item" },
    { "field": "notifyEmail", "code": "Email",    "message": "must be a well-formed email address" }
  ]
}
```

### The standard shape: RFC 9457 Problem Details

`application/problem+json` defines common members, so clients can handle any API's errors uniformly:

| Member | Meaning |
|---|---|
| `type` | A URI identifying the **kind** of problem (stable; may link to docs) |
| `title` | Short human summary of the type (doesn't vary per occurrence) |
| `status` | The HTTP status code |
| `detail` | Explanation of **this** occurrence |
| `instance` | URI of the specific occurrence/request |
| *extensions* | Your own: `errors`, `traceId`, `retryAfterSeconds`, `code` |

Spring 6 / Boot 3 supports it natively (`ProblemDetail`, `ErrorResponse`, `spring.mvc.problemdetails.enabled=true`).

### Machine-readable codes beat message parsing

Clients shouldn't parse English sentences to decide what to do. Give each error a **stable code** they can switch on, and treat the `message` as display text that may change or be localised:

```json
{ "field": "qty", "code": "MIN", "message": "must be at least 1", "limit": 1 }
{ "type": ".../insufficient-stock", "sku": "TEA-250", "available": 3, "requested": 5 }
```

Document the codes; never change a code's meaning (it's part of the contract).

### What to include, what to hide

| Include | Never include |
|---|---|
| Which **field** and **rule** failed | Stack traces, class names, package names |
| Safe **limits** (`max 50 items`) | SQL, table/column/constraint names |
| A **trace/correlation id** for support | Hostnames, file paths, library versions |
| What the client can do (retry after, fix field) | Whether a user/email exists, when it would enable enumeration (login errors say "invalid credentials", not "no such user") |
| A link to documentation | Secrets, tokens, the rejected password |
| `Retry-After` on 429/503 | Raw input echoed back unescaped (log injection and XSS in naive clients) |

The **trace id** is the bridge: the client sees `traceId: 9f3c2b7a...`; the support engineer searches the logs for it and finds the full stack trace and context. Details for developers belong in logs, not in responses.

### Mapping common failures to responses

| Situation | Status | Notes |
|---|---|---|
| Malformed JSON, wrong type | 400 | Generic message; don't echo parser internals |
| Constraint violations | 400 (or 422) | Per-field list |
| Unknown resource | 404 | Same response for "doesn't exist" and "not yours" if existence is sensitive |
| Not authenticated | 401 | `WWW-Authenticate` header |
| Not allowed | 403 | No detail on *why* beyond a generic message |
| Duplicate / state conflict | 409 | Include the conflicting identifier if safe |
| Optimistic lock failure | 409 or 412 | "The resource was modified, reload and retry" |
| Rate limited | 429 | `Retry-After` |
| Downstream timeout | 504 / 503 | `Retry-After`; never expose the downstream URL |
| Bug | 500 | Generic message + trace id; alert |

### Translating persistence errors

Database errors must be translated into domain terms at the repository boundary (the exceptions lesson's wrapping):

```java
try {
    return repo.save(order);
} catch (DataIntegrityViolationException e) {
    if (isUniqueViolation(e, "uk_orders_reference")) throw new DuplicateOrderException(order.reference(), e);   // → 409
    throw e;
}
```

Spring's `DataAccessException` hierarchy already normalises vendor codes (`DuplicateKeyException`, `OptimisticLockingFailureException`, `DeadlockLoserDataAccessException`), so you can catch those without parsing SQL states.

### Internationalisation

For user-facing messages, use `MessageSource` with message keys (`{validation.qty.min}`) and the `Accept-Language` header; return the **code** too so apps can render their own text. For machine clients, English plus codes is typically enough.

### Logging versus responding

- **4xx caused by client mistakes:** log at DEBUG/INFO (count them, don't spam ERROR); watch rates for abuse and for client bugs after releases
- **5xx:** log at ERROR once, with stack trace and the trace id
- **Don't log secrets or full request bodies** with personal data (mask card numbers, passwords, tokens, national ids)
- **Metrics:** count by status and by error code (`http.server.requests`, custom `api.errors{code=...}`): a spike in `NotBlank` on one field after a mobile release is a client regression you can catch within minutes

### Designing for the consumer

1. **Same error shape for every failure**, including filter-level ones (401/403) and framework ones (404 for unknown paths, 405, 415)
2. **Report all field errors at once**, capped (say 20)
3. **Stable codes**, documented in the OpenAPI spec (`responses: 400: content: application/problem+json`)
4. **Test the contract:** a test per error type asserts status, content type, codes and absence of internals (`not(containsString("Exception"))`)
5. **Review error messages** like UI copy: plain, specific, polite; no blame, no jargon

```java
@Test void unexpectedErrorDoesNotLeakInternals() throws Exception {
    given(service.place(any())).willThrow(new IllegalStateException("password=hunter2 jdbc:postgresql://db.internal"));
    mvc.perform(post("/orders").contentType(APPLICATION_JSON).content(validJson))
       .andExpect(status().isInternalServerError())
       .andExpect(jsonPath("$.detail", not(containsString("hunter2"))))
       .andExpect(jsonPath("$.detail", not(containsString("db.internal"))))
       .andExpect(jsonPath("$.traceId").exists());
}
```

### The whole answer, in one minute

> "I validate at the edge: Bean Validation constraints declared on request records, `@NotBlank`, `@Size`, `@Min`, `@Valid` on nested objects, enforced by `@Valid` on the controller parameter so the framework rejects bad input before my method runs, while business rules needing data live in the service and uniqueness is enforced by a database constraint. One `@RestControllerAdvice` maps exceptions to responses in RFC 9457 Problem Details format: 400 with a per-field list of stable codes and messages for validation, 404, 409 and so on for domain errors, and a generic 500 with a trace id for anything unexpected, with the stack trace logged once on the server. Responses tell the client what to fix, and never leak stack traces, SQL, constraint names or whether an account exists, and tests assert both the shape and the absence of internals."

### Reading the diagram

Four boxes: `input (untrusted)`, `validation (constraints)`, `advice (one place)` and `problem (400 with fields)`. **The last box is what the client finally holds: a status and a list of fields to fix, with nothing from the middle boxes' internals.** Say which two details you would put in the log but not in the response for an unexpected failure.

### What an interviewer will push on

*"What should a validation error response look like?"* "A 400 in a consistent format such as RFC 9457 problem details, with a list of field errors, each with a stable code and a human message, plus a trace id, and without internals like stack traces, SQL or class names."

*"Why not return the exception message directly?"* "It can leak implementation details and sensitive data, it's unstable as a contract, and it's unhelpful to clients. I return a mapped, curated message with a stable code and keep the detailed exception in the logs under a trace id."

> **New words**
> - **Problem Details (RFC 9457):** the standard JSON error format.
> - **Error code:** a stable machine-readable identifier.
> - **Trace id:** an identifier linking a response to log entries.
> - **Enumeration:** discovering valid accounts via different errors.
> - **`DataAccessException`:** Spring's database error hierarchy.
> - **`MessageSource`:** localised message lookup.
> - **Contract test:** checks the API's observable behaviour.
> - **Log injection:** forging log lines through unescaped input.

### Check yourself

**1. Why return a trace id in an error response?**
It lets support find the full details in the logs without exposing them to the client.

**2. Why should a login failure say "invalid credentials" rather than "no such user"?**
Different messages let attackers enumerate which accounts exist.
