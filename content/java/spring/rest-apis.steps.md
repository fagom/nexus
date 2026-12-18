## 1
### Route: method and path

Think of a **hospital reception**. A visitor arrives with a request: "I want to see the records for patient 7". The receptionist reads two things: *what do you want to do* (view, add, update, remove) and *which thing* (patient 7), and sends them to the right desk. A web API's front door does exactly this with an **HTTP method** (the verb) and a **path** (the noun): `GET /orders/7`.

The caption: *"Annotations map requests to handler methods."* The picture shows one box: `request (GET /orders/7)`.

### HTTP in 60 seconds

A request has: a **method**, a **path** (with optional query string), **headers**, and an optional **body**. A response has: a **status code**, headers and an optional body.

```
GET /orders/7?expand=items HTTP/1.1
Host: api.shop.example
Accept: application/json
Authorization: Bearer eyJ...

HTTP/1.1 200 OK
Content-Type: application/json
{"id":7,"status":"PAID","total":185000}
```

| Method | Meaning | Safe? | Idempotent? | Body |
|---|---|---|---|---|
| **GET** | Read | Yes (no changes) | Yes | No |
| **POST** | Create or perform an action | No | **No** | Yes |
| **PUT** | Replace a resource entirely | No | Yes | Yes |
| **PATCH** | Partially update | No | Usually not guaranteed | Yes |
| **DELETE** | Remove | No | Yes | Rarely |

**Safe** = doesn't change server state (so caches, crawlers and prefetchers may call it freely). **Idempotent** = repeating gives the same end state as doing it once (so clients can safely retry after a timeout). A retry of `POST /orders` could create two orders, which is why payments use **idempotency keys** (the production module).

### REST in practice

REST is a style where **resources** (nouns: orders, customers) are identified by URLs and manipulated by the standard HTTP verbs:

```
GET    /orders            list orders (with filtering and paging)
POST   /orders            create an order
GET    /orders/7          fetch one
PUT    /orders/7          replace
PATCH  /orders/7          change some fields
DELETE /orders/7          remove
GET    /orders/7/items    sub-resource
POST   /orders/7/cancel   an action that doesn't fit CRUD (use a verb sub-resource sparingly)
```

Conventions that make APIs predictable: plural nouns, lowercase, hyphens, no verbs in the path for CRUD, stable ids, versioning when a break is unavoidable (`/v2/...`), and the same error shape everywhere.

### Spring MVC controllers

```java
@RestController                              // @Controller + @ResponseBody: return values are written to the body
@RequestMapping("/orders")
class OrderController {
    private final OrderService service;
    OrderController(OrderService service) { this.service = service; }

    @GetMapping("/{id}")                     // GET /orders/7
    OrderResponse get(@PathVariable long id) {
        return service.find(id);
    }

    @GetMapping                              // GET /orders?status=PAID&page=0&size=20
    Page<OrderResponse> list(@RequestParam(required = false) Status status, Pageable pageable) {
        return service.list(status, pageable);
    }

    @PostMapping                             // POST /orders
    ResponseEntity<OrderResponse> create(@RequestBody CreateOrderRequest req) { ... }

    @DeleteMapping("/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    void delete(@PathVariable long id) { service.delete(id); }
}
```

The annotations map the request to the method:

| Annotation | Source of the argument |
|---|---|
| `@PathVariable` | A segment of the path (`/orders/{id}`) |
| `@RequestParam` | The query string (`?status=PAID`) or form field |
| `@RequestBody` | The request body, deserialised (next step) |
| `@RequestHeader` | A header |
| `@CookieValue` | A cookie |
| `@AuthenticationPrincipal` | The logged-in user (security lesson) |
| `Pageable`, `Principal`, `HttpServletRequest` | Supplied by the framework |

### How a request reaches the method

Spring MVC's pipeline (simplified):

```
HTTP request
  → servlet container (Tomcat) parses it, a thread picks it up
  → filters (security, logging, CORS, request id)
  → DispatcherServlet: finds the HandlerMapping match for method + path
  → interceptors
  → argument resolvers: path variables, query params, JSON body → Java objects (+ validation)
  → YOUR controller method
  → return value → HttpMessageConverter writes JSON (or ResponseEntity sets status/headers)
  → exception? → @ControllerAdvice error handlers (the next lesson)
  → filters (post) → response
```

Understanding this order explains many "why didn't my code run" mysteries: a security filter rejects before your method; a failed conversion produces 400 before your code; an exception handler formats errors afterward.

### Designing resource URLs and shapes

| Principle | Example |
|---|---|
| **Nouns, plural** | `/orders`, not `/getOrders` |
| **Hierarchy shows ownership** | `/customers/12/orders` (shallow: avoid >2 levels) |
| **Filter via query params** | `/orders?status=PAID&from=2026-12-01` |
| **Sort and paginate** | `?sort=createdAt,desc&page=0&size=20` |
| **Don't leak storage** | Expose stable public ids, not auto-increment primary keys if enumeration matters (security lesson) |
| **Consistent naming** | `camelCase` JSON fields throughout |
| **Representations ≠ database rows** | Separate DTO records for requests and responses |
| **Actions as sub-resources** | `POST /orders/7/refunds` creates a refund resource |

```java
record CreateOrderRequest(long customerId, List<ItemRequest> items, String couponCode) {}
record OrderResponse(long id, Status status, long totalPaise, Instant createdAt, List<ItemResponse> items) {}
```

Separate request and response types so clients can't set server-owned fields (`id`, `status`, `createdAt`: *mass assignment* vulnerability) and so the entity layout can change without changing the contract.

### Reading the diagram

One box: `request (GET /orders/7)`. **Two parts decide where it goes: the method `GET` says "read", the path `/orders/7` says "this order"; Spring matches both to exactly one controller method.** Say which annotation reads the `7` out of the path.

### What an interviewer will push on

*"What's the difference between PUT and PATCH, and POST?"* "PUT replaces a whole resource and is idempotent; PATCH applies a partial change; POST creates or triggers an action and isn't idempotent, so retries need an idempotency key."

*"How does Spring route a request to a method?"* "The DispatcherServlet consults handler mappings built from `@RequestMapping` and its variants, matching HTTP method and path, then resolves arguments from path variables, query parameters and the body, invokes the method and converts the return value into the response."

> **New words**
> - **REST:** resource-oriented API style using HTTP verbs.
> - **Resource:** a noun the API exposes, such as an order.
> - **Idempotent:** repeating has the same effect as once.
> - **Safe method:** one that doesn't change state.
> - **`DispatcherServlet`:** Spring MVC's front controller.
> - **DTO:** a data transfer object for requests and responses.
> - **Mass assignment:** a client setting fields it shouldn't.
> - **Query string:** the `?key=value` part of a URL.

### Check yourself

**1. Which HTTP methods are idempotent?**
GET, PUT and DELETE (POST normally isn't).

**2. Why use separate request and response DTOs rather than the entity?**
To stop clients setting server-owned fields and to decouple the contract from storage.

## 2
### Convert: JSON in and out

The caption: *"Records are read from and written to the body."* The picture adds `controller (parse)` and `service (logic)`: `request → controller → service`.

### Messages become objects

You never parse JSON by hand in a controller. **`HttpMessageConverter`s** (Jackson for JSON) translate between the HTTP body and Java types, chosen by the **`Content-Type`** (what the client sends) and **`Accept`** (what it wants back) headers:

```java
@PostMapping(consumes = "application/json", produces = "application/json")
ResponseEntity<OrderResponse> create(@RequestBody CreateOrderRequest req) {
    OrderResponse created = service.create(req);
    return ResponseEntity.created(URI.create("/orders/" + created.id())).body(created);
}
```

```
POST /orders
Content-Type: application/json
{"customerId": 12, "items": [{"sku":"TEA-250","qty":2}], "couponCode":"DIWALI"}
```

Jackson reads the body into the `CreateOrderRequest` record, as covered in the serialisation lesson. If the JSON is malformed or has a wrong type, Spring responds **400** before your method runs. If the client sends a `Content-Type` you don't accept, **415**; an `Accept` you can't produce, **406**; a method not allowed on that path, **405**.

### The controller's job: thin

A controller should only: **parse and validate the request, call a service, shape the response.** Business rules belong in the service layer:

```java
@PostMapping
ResponseEntity<OrderResponse> create(@Valid @RequestBody CreateOrderRequest req, @AuthenticationPrincipal UserPrincipal user) {
    Order order = orderService.place(user.id(), req.toCommand());         // all logic is here
    return ResponseEntity.created(location(order.id())).body(OrderResponse.from(order));
}
```

Why thin controllers:

| Reason | Detail |
|---|---|
| **Testability** | Business logic is testable without HTTP (the unit-testing lesson); controller tests only check mapping, status codes and JSON shape |
| **Reuse** | The same service serves REST, a message consumer and a scheduled job |
| **Transactions** | Boundaries belong in services (the transactions lesson) |
| **Clarity** | Web concerns (status codes, headers) stay at the edge; domain code knows nothing of HTTP |

```
Controller  →  Service (business rules, transactions)  →  Repository (data)
 HTTP in/out      domain objects                            SQL / JPA
```

### Mapping layers: DTOs and domain objects

```java
record CreateOrderRequest(@NotNull Long customerId, @NotEmpty List<@Valid ItemRequest> items, String couponCode) {
    PlaceOrder toCommand() { return new PlaceOrder(customerId, items.stream().map(ItemRequest::toLine).toList(), Optional.ofNullable(couponCode)); }
}
record OrderResponse(long id, Status status, long totalPaise, Instant createdAt) {
    static OrderResponse from(Order o) { return new OrderResponse(o.id(), o.status(), o.total().paise(), o.createdAt()); }
}
```

Hand-written mapping methods are explicit and compile-checked; libraries like **MapStruct** generate them. Avoid exposing JPA entities directly: lazy-loading proxies, bidirectional relations (infinite JSON recursion), and internal fields leak into the API.

### Content details

| Topic | Guidance |
|---|---|
| **Dates and times** | ISO-8601 in UTC: `2026-12-24T09:30:00Z` (`Instant`); dates as `2026-12-24` (`LocalDate`) |
| **Money** | Integer minor units (paise) plus currency code, or a decimal *string*; never `double` |
| **Ids** | Numbers or strings; for 64-bit ids read by JavaScript send strings (precision beyond 2⁵³) |
| **Enums** | Stable string names, not ordinals; document the set and tolerate unknown values on the client |
| **Nulls** | Decide: omit or explicit `null`; be consistent (`spring.jackson.default-property-inclusion=non_null`) |
| **Unknown fields in requests** | Ignore for evolvability, or reject for strict APIs (serialisation lesson) |
| **Large bodies** | Limit sizes (`server.tomcat.max-swallow-size`, `spring.servlet.multipart.max-file-size`); stream uploads |
| **Character set** | UTF-8 always |

### Pagination: don't return everything

```java
@GetMapping
Page<OrderResponse> list(@RequestParam(defaultValue = "0") int page, @RequestParam(defaultValue = "20") @Max(100) int size) { ... }
```

Rules:

1. **Always cap the page size** (`size ≤ 100`), or one request can pull a million rows and bring down the service
2. **Offset paging** (`?page=500&size=20`) gets slower with depth (the database skips 10,000 rows) and can skip or duplicate items when data changes between pages
3. **Cursor (keyset) paging** (`?after=<opaque cursor>&limit=20`) stays fast and stable, using the last item's sort key (the sorting lesson's keyset paging), the right default for feeds and large tables
4. Return paging metadata or links: `{ "items": [...], "nextCursor": "eyJpZCI6..." }`
5. Provide **deterministic sorting** (a tie-breaker such as `id`), or pages overlap

### Content negotiation, caching and compression

- **ETag / `If-None-Match`:** let clients revalidate and get `304 Not Modified` instead of a body
- **`Cache-Control`** on GET responses that can be cached (`max-age`, `private`, `no-store` for sensitive data)
- **Compression** (`server.compression.enabled=true`) for JSON larger than ~1 KB
- **HTTP/2** for multiplexing; **keep-alive** connections
- **Conditional updates**: `If-Match: "<etag>"` on PUT to prevent lost updates (the response is `412 Precondition Failed` if changed)

### Reading the diagram

Three boxes: `request (GET /orders/7)`, `controller (parse)` and `service (logic)`. **The controller box turns text into typed objects and passes only those to the service; the service never sees HTTP, which is why its logic can be tested without a server.** Say which layer should decide whether a customer may place an order above a credit limit.

### What an interviewer will push on

*"What should a controller do and not do?"* "It handles the HTTP concerns: mapping the route, converting and validating the request into types, calling a service and shaping the response with the right status and headers. Business rules, transactions and data access live in services and repositories, which keeps them testable and reusable."

*"How do you paginate large lists?"* "Cap the page size and prefer cursor or keyset pagination with a deterministic sort for large or changing data, because offset paging slows down with depth and can skip or repeat rows; return the next cursor or links."

> **New words**
> - **`HttpMessageConverter`:** converts between HTTP bodies and objects.
> - **`Content-Type` / `Accept`:** what is sent / what is wanted.
> - **`@RequestBody` / `@ResponseBody`:** bind the body to a parameter / return value.
> - **Service layer:** where business logic lives.
> - **Cursor (keyset) pagination:** paging by the last seen key.
> - **ETag:** a version tag for a representation.
> - **MapStruct:** a mapping-code generator.
> - **415 / 406:** unsupported media type / not acceptable.

### Check yourself

**1. What status results from sending a body in an unsupported `Content-Type`?**
415 Unsupported Media Type.

**2. Why cap page size on the server?**
A client could otherwise request millions of rows in one call and overload the service.

## 3
### Answer: the right code

The caption: *"201 with a location for created, 404 for absent, 409 for conflict."* The picture's last box: `response (200 or 404)`.

### Status codes are part of the contract

Clients, proxies, retry libraries, monitoring and caches act on the **status code** before reading the body. Returning `200 OK` with `{"error": "not found"}` breaks all of them: dashboards show 100% success, retries trigger wrongly, caches store errors. Use the code that says what happened:

| Code | Meaning | Use when |
|---|---|---|
| **200 OK** | Success with a body | GET, successful PUT/PATCH returning the resource |
| **201 Created** | A resource was created; `Location` header gives its URL | POST creating something |
| **202 Accepted** | Accepted for asynchronous processing | Long-running work; return a status URL |
| **204 No Content** | Success, no body | DELETE, or PUT with nothing to return |
| **304 Not Modified** | Cached copy still valid | Conditional GET |
| **400 Bad Request** | Malformed or invalid input | Bad JSON, validation failures |
| **401 Unauthorized** | Not authenticated (really "unauthenticated") | Missing or invalid credentials |
| **403 Forbidden** | Authenticated but not allowed | Role/ownership check failed |
| **404 Not Found** | No such resource (or hidden from you) | Unknown id |
| **405 Method Not Allowed** | Path exists, verb doesn't | `DELETE /reports` |
| **409 Conflict** | Conflicts with current state | Duplicate, version mismatch, invalid state transition |
| **410 Gone** | Existed, deliberately removed | Retired endpoints |
| **412 Precondition Failed** | `If-Match` etag mismatch | Optimistic concurrency |
| **415 / 406** | Unsupported / unacceptable media type | Content negotiation |
| **422 Unprocessable Content** | Well-formed but semantically invalid | Business rule violation (or use 400 consistently) |
| **429 Too Many Requests** | Rate limited; `Retry-After` | Throttling |
| **500 Internal Server Error** | Our bug | Unexpected failure |
| **502 / 503 / 504** | Bad gateway / unavailable / gateway timeout | Dependency down, overloaded (`Retry-After`), timeout |

Groups: **2xx** success, **3xx** redirect or cached, **4xx** the client should change something, **5xx** the server failed (and the client may retry later). Monitoring pivots on this: alert on rising 5xx; 4xx spikes mean a client bug or an attack.

### In code

```java
@GetMapping("/{id}")
ResponseEntity<OrderResponse> get(@PathVariable long id) {
    return service.find(id)                                       // Optional<Order>
            .map(OrderResponse::from)
            .map(ResponseEntity::ok)                               // 200 with body
            .orElseGet(() -> ResponseEntity.notFound().build());  // 404
}

@PostMapping
ResponseEntity<OrderResponse> create(@Valid @RequestBody CreateOrderRequest req) {
    Order order = service.place(req.toCommand());
    URI location = ServletUriComponentsBuilder.fromCurrentRequest().path("/{id}").buildAndExpand(order.id()).toUri();
    return ResponseEntity.created(location).body(OrderResponse.from(order));          // 201 + Location: /orders/812
}

@PostMapping("/{id}/cancel")
ResponseEntity<Void> cancel(@PathVariable long id) {
    service.cancel(id);                                            // throws OrderNotCancellableException → 409 via the error advice
    return ResponseEntity.noContent().build();                      // 204
}
```

Mapping *exceptions* to codes in one place (`@ControllerAdvice`) keeps controllers clean: `OrderNotFoundException` → 404, `DuplicateOrderException` → 409, `ValidationException` → 400 (the next lesson).

### Idempotency and safe retries

Networks fail: a client sends `POST /orders`, the response is lost, the client retries: two orders. Remedies:

- Make writes **idempotent by design:** `PUT /orders/{clientGeneratedId}` creates or replaces
- Accept an **`Idempotency-Key`** header on POST: the server stores the key with the first result and returns the same result for repeats (Stripe-style); the production module covers the details
- Return **409** or the original result for duplicates, never a second side effect
- Use `Retry-After` and documented retry guidance for 429/503

### Versioning and compatibility

APIs are contracts; breaking them breaks clients you can't upgrade (mobile apps live for years). Habits:

1. **Additive changes only:** new optional fields, new endpoints; never remove or repurpose fields (the serialisation lesson's evolution rules)
2. **Version when you must:** URL (`/v2/orders`), header, or media type; keep v1 running with a deprecation date and usage metrics
3. **`Deprecation` and `Sunset` headers** announce retirement
4. **Tolerant clients**: ignore unknown fields and unknown enum values
5. **Contract tests** (Pact, Spring Cloud Contract) verify provider and consumer agree
6. **Document with OpenAPI** (springdoc generates `/v3/api-docs`): a machine-readable contract used to generate clients, mocks and docs; check it into CI diffs to catch accidental breaks (`openapi-diff`)

### Testing controllers

```java
@WebMvcTest(OrderController.class)
class OrderControllerTest {
    @Autowired MockMvc mvc;
    @MockitoBean OrderService service;

    @Test void returns404WhenMissing() throws Exception {
        given(service.find(7)).willReturn(Optional.empty());
        mvc.perform(get("/orders/7")).andExpect(status().isNotFound());
    }
    @Test void createReturns201WithLocation() throws Exception {
        given(service.place(any())).willReturn(order(812));
        mvc.perform(post("/orders").contentType(APPLICATION_JSON).content("""
                {"customerId":12,"items":[{"sku":"TEA-250","qty":2}]}"""))
           .andExpect(status().isCreated())
           .andExpect(header().string("Location", endsWith("/orders/812")))
           .andExpect(jsonPath("$.status").value("NEW"));
    }
}
```

`@WebMvcTest` loads only the web slice: fast, and focused on mapping, status codes, JSON shape and validation. Business logic is covered by separate unit tests.

### A response checklist

- Right **status code** (not 200 for everything)
- **`Location`** on 201; **`Retry-After`** on 429/503
- **Consistent error body** (next lesson)
- No internals (stack traces, SQL, class names) in responses
- **`Content-Type`** matches the body; UTF-8
- **Cache headers** appropriate (`no-store` for private data)
- **Request id / trace id** header echoed for support
- Measured: latency and status-code metrics per route (`http.server.requests` in Micrometer)

### The whole answer, in one minute

> "A REST API exposes resources as nouns and uses HTTP methods for actions, with GET safe, PUT and DELETE idempotent, and POST needing idempotency keys for safe retries. In Spring MVC, `@RestController` methods are mapped by `@GetMapping` and friends, with arguments resolved from path variables, query parameters and the JSON body through Jackson, and the controller stays thin: it validates and converts input into typed DTOs, calls a service that owns the business logic and transactions, and shapes the response. Status codes are part of the contract: 200, 201 with a `Location`, 204, 400, 404, 409, 429 with `Retry-After`, and 5xx only for our faults, with exceptions mapped in one advice. Lists are paginated with a capped page size, preferably by cursor; the contract evolves additively, is documented in OpenAPI and guarded by contract tests."

### Reading the diagram

Four boxes: `request (GET /orders/7)`, `controller (parse)`, `service (logic)` and `response (200 or 404)`. **The last box is where the service's answer, found or absent, becomes a status code: the same lookup produces 200 with a body or 404 with none, and the code is what clients, caches and dashboards act on.** Say which status you return when creating an order and where the new order's URL goes.

### What an interviewer will push on

*"Which status codes would you return for create, missing, duplicate and invalid input?"* "201 with a `Location` header for created, 404 for a missing resource, 409 for a duplicate or state conflict, and 400, or 422 if I distinguish semantic errors, for invalid input; 5xx only for our own failures."

*"How do you make a POST safe to retry?"* "Support an idempotency key: the server records the key with the first outcome and returns the same result for repeats, or I make the operation idempotent by using client-supplied ids with PUT."

> **New words**
> - **Status code:** the numeric outcome in an HTTP response.
> - **`Location` header:** the URL of a newly created resource.
> - **Idempotency key:** a client token making a POST safe to retry.
> - **OpenAPI:** a machine-readable API description.
> - **`@WebMvcTest`:** a test slice for controllers.
> - **`MockMvc`:** simulates requests without a server.
> - **`Retry-After`:** header telling clients when to retry.
> - **Deprecation / Sunset:** headers announcing API retirement.

### Check yourself

**1. Why is "200 OK with an error in the body" harmful?**
Clients, caches, retries and dashboards rely on the status code, so errors are treated as successes.

**2. Which header should accompany a 201 response?**
`Location`, giving the new resource's URL.
