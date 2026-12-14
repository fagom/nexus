## 1
`@GetMapping("/orders/{id}")` on a `@RestController` method receives the path value as a parameter. Use nouns for resources and HTTP methods for actions: GET reads and is safe, PUT replaces and is idempotent, POST creates or triggers. Idempotence tells clients what they may retry.

## 2
A method parameter `@RequestBody CreateOrder body` is filled from JSON, and a returned record is serialised. Keep these request and response records separate from entities, so a new database column does not appear in the API and a client cannot set fields such as `isAdmin`.

## 3
`ResponseEntity.created(uri)` returns 201 with the new address. Use 400 for invalid input, 401 for not signed in, 403 for not allowed and 429 for rate limited. A 200 carrying an error message defeats clients, retries and monitoring, which all rely on the status.
