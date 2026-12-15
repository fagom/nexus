### What this is about
An HTTP API tells callers what happened through its **status code**. You build the create and read endpoints of a small order service that answers correctly.

### What you need to know
- `@PostMapping`, `@GetMapping`, `@RequestBody`, `@PathVariable`.
- `ResponseEntity.created(uri).body(x)` gives 201 with `Location`.
- `ResponseEntity.badRequest().build()` gives 400.
- `ResponseEntity.of(Optional)` gives 200 or 404.
- Requests run concurrently: use an `AtomicLong` for ids.

### What you'll do
Run the first cell to start a server and call it. Then do the task.

## Task 1
Complete the `Orders` controller:
- `POST /orders` with `{"item":"book","quantity":2}` → **201**, header `Location: /orders/{id}`, and the order. Ids start at 1.
- A blank item or quantity below 1 → **400**.
- `GET /orders/{id}` → the order, or **404**.
