## Decisions and trade-offs

- **REST** is easy to call and cache; **gRPC** is compact, typed and streams, and needs more tooling; **GraphQL** lets clients shape responses and moves cost control to the server.
- **Versioning:** adding optional fields is cheap; breaking changes need two versions running and a way to know who still calls the old one.
- **Pagination:** cursors stay correct while data changes; offsets are simple and drift.

## How it fails

One GraphQL query asks for thousands of nested objects. A field is renamed and old mobile apps, which cannot be forced to update, break. Errors are returned as success. Chatty APIs make a screen need twenty sequential calls, which is tolerable in the office and unusable on a mobile network.

## In production

Publish a schema and check changes against it in the build. Limit page size, query depth and request size. Give every client an identity so you can rate-limit and contact them. Require idempotency keys on operations that create or charge. Track usage per endpoint and version before removing anything.
