## Test doubles

- **Stub:** returns prepared answers.
- **Fake:** a working implementation, such as a map-backed repository.
- **Mock:** records calls so the test can verify them.

Mockito creates mocks (`mock(Gateway.class)`, `when(...).thenReturn(...)`, `verify(...)`). A few hand-written fakes often read better and survive refactoring.

## Integration tests

Run the real database, broker or HTTP server, usually in containers (Testcontainers is the common tool). Spring offers test slices that start only the web or data layer.

## Decisions and trade-offs

- More mocks give speed and weaker confidence. A test whose setup mirrors the implementation only proves the code does what it does.
- **Contract tests** between services check that provider and consumer agree without running the whole system.

## How it fails

- A mock returns something the real dependency never would, so tests pass and production fails.
- Shared database state between tests causes order dependence.
- Nobody tests a timeout, so the first one in production is handled by luck.

## In production

For each dependency, write tests for slow, failing, returning nonsense and returning partial data. Where a test environment cannot reproduce a failure, inject faults deliberately in staging and watch whether alerts fire and users see something sensible.
