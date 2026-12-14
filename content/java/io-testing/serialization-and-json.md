## JSON with Jackson

Spring Boot 4 ships Jackson 3, whose classes are in `tools.jackson`. A `JsonMapper` writes and reads records: `mapper.writeValueAsString(order)` and `mapper.readValue(text, Order.class)`. Configure it once and reuse it; it is thread-safe.

Generic types need a type reference, because of erasure.

## Evolution

Services are never all upgraded at once, so new code reads old data and old code reads new data. Safe changes: add an optional field; stop requiring one. Unsafe: rename, change type, change meaning, reuse a removed name.

## Decisions and trade-offs

- **Expose entities directly?** It couples your database schema to your API and can leak fields. Map to separate request and response types.
- **Strict or tolerant reading?** Tolerate unknown fields between services; be strict for user input where a typo should be an error.
- **Schema registry** adds process but catches breaking changes before deploy.

## How it fails

- A renamed field silently becomes null in an old consumer.
- A huge or deeply nested document exhausts memory or the stack.
- Money as a JSON number loses precision in some clients.
- Time without a zone is read differently by different services. Use `Instant` in ISO-8601.

## In production

Set maximum body and string sizes. Keep sample payloads from earlier versions as test fixtures and parse them in CI. Never enable polymorphic typing that takes class names from the input.
