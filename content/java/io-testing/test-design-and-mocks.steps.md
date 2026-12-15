## 1
`CheckoutService` receives a `PaymentGateway` through its constructor. Production passes the real client and a test passes a stand-in. If the class creates the client itself with `new`, there is nowhere to substitute, and the test would need a live payment provider.

## 2
An `InMemoryOrderRepository` backed by a map behaves like the real thing and lets the test assert on stored orders. A chain of `when(...).thenReturn(...)` mocks repeats the implementation, so refactoring breaks tests that should pass. Use a real database in a container to verify the SQL itself.

## 3
Let the fake gateway throw a timeout and assert that no order is marked paid and that a retry carries the same idempotency key. These paths rarely happen on a developer's machine, so without such tests they run for the first time during an outage.
