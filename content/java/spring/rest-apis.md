## Controllers

`@RestController` with `@GetMapping("/orders/{id}")`, `@PostMapping`, `@PathVariable`, `@RequestParam` and `@RequestBody`. Return `ResponseEntity` when you need to set status or headers.

Keep controllers thin: parse, call a service, translate the result.

## Contract

Paginate lists with a bounded `limit` and a cursor. Return the same error shape everywhere. Add fields rather than change them; version only when you must break.

## Decisions and trade-offs

- **REST or gRPC?** REST with JSON is universal and easy to debug; gRPC has a schema, is compact and streams, and needs more tooling in browsers.
- **Synchronous or accept-and-poll?** Work longer than a few seconds should return 202 with a status URL.

## How it fails

- `200` with an error in the body: retries, caches and monitoring all treat it as success.
- A list endpoint without a limit returns the whole table.
- A retried POST creates two orders.
- Sequential ids in URLs without authorisation checks let anyone read others' records.

## In production

Check ownership on every object access, not only that the caller is logged in. Publish an OpenAPI description, record latency and status per route, and rate-limit by caller.
