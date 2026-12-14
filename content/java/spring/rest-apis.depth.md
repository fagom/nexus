## Going deeper

A request passes servlet filters, the dispatcher, handler mapping, interceptors, argument resolution, your method and message conversion. Each request occupies a thread for its duration unless virtual threads or async are used. `RestClient` is the modern synchronous client; give it connect and read timeouts, because defaults can wait for ever. Problem Details responses can be enabled for framework errors so all failures share a shape.

## Harder questions, answered

**How would you make `POST /orders` safe to retry?** Require an idempotency key, store it with the result in the same transaction and return the saved response for a repeat.

**How do you paginate stably?** Keyset pagination on a unique ordering, returning an opaque cursor.

## A worked example

```java
@RestController
@RequestMapping("/orders")
class OrderController {
    @PostMapping
    ResponseEntity<OrderView> create(@RequestHeader("Idempotency-Key") String key,
                                     @Valid @RequestBody CreateOrder body) {
        Order order = service.create(key, body);
        return ResponseEntity.created(URI.create("/orders/" + order.id()))
                             .body(OrderView.of(order));
    }

    @GetMapping
    Page<OrderView> list(@RequestParam(required = false) String after,
                         @RequestParam(defaultValue = "20") @Max(100) int limit) { ... }
}
```

The controller only translates between HTTP and the service. The key lets a client retry a create safely. The list is paged by a cursor with an upper limit, so no request can ask for everything.

## Common mistakes

- Verbs in paths, such as `/createOrder`.
- Returning entities.
- Offset paging over large, changing data, which gets slower and skips rows.
- 500 for a client's mistake.
- No limit on page size or body size.
- Breaking changes without a versioning or deprecation plan.

## What interviewers probe

Expect an API design exercise. Talk through resources, methods, status codes, pagination, idempotency, errors in one shape, authentication and rate limits. Then evolution: add fields freely, never change the meaning of one, and announce removals. You may be asked about PUT against PATCH: PUT replaces the whole resource, PATCH changes part of it. Long-running work should return 202 with a status URL instead of holding the connection open.

## Check yourself

**Is DELETE idempotent if the second call returns 404?** Yes. Idempotence is about the effect on the server, which is the same after one call or several, not about the response.

## Practice

Design and build the endpoints for a small library: list books with a cursor, borrow one, return one. Decide the status for borrowing a book that is already out, make borrowing idempotent with a key, and reject a page size above the limit.

Write a test for each status code you promise, using `MockMvc` or a test client. Then add a field to a response and confirm an old client still works, and rename one and see what breaks.

Document it with OpenAPI generated from the code and read it as a stranger would. If you have to explain something that the document does not say, such as which errors can be retried, add it. Consumers build against what is written, and whatever they observe, whether you meant to promise it or not.

## In one minute

Resources are nouns and methods are actions. Accept and return dedicated records, answer with the status that describes the outcome, page every list, cap every size, make unsafe creates retryable with a key and keep one error shape. Add to an API freely, but change or remove only with a plan your consumers know about. Controllers translate; services decide.

## One more question

**How do you version an API?** Avoid needing to, by only adding. When a breaking change is unavoidable, publish a new path or media type, run both for an announced period, measure who still calls the old one and tell them directly before removing it.

Say this early.
Do this early.
