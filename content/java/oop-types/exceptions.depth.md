## Going deeper

Checked exceptions must be declared or handled; unchecked ones signal programming errors or conditions the caller cannot sensibly recover from. `try`-with-resources closes in reverse order and attaches failures from `close` as suppressed exceptions, so the original is not lost. Returning from `finally` discards an exception silently. Creating an exception captures the stack, which is costly if used for ordinary control flow. Catching `Throwable` also catches `OutOfMemoryError`, after which the program's state cannot be trusted.

## Harder questions, answered

**How should layers translate exceptions?** Wrap the low-level cause in one that means something to the caller, always passing the cause to the constructor.

**What about `InterruptedException`?** Either propagate it or restore the flag with `Thread.currentThread().interrupt()`. Logging and carrying on breaks cancellation and shutdown.

## A worked example

```java
public Order load(String id) {
    try (var conn = pool.getConnection();
         var ps = conn.prepareStatement("select * from orders where id = ?")) {
        ps.setString(1, id);
        try (var rs = ps.executeQuery()) {
            if (!rs.next()) throw new OrderNotFound(id);
            return map(rs);
        }
    } catch (SQLException e) {
        throw new OrderStoreException("loading order " + id, e);
    }
}
```

Resources close in reverse order even when something throws. A missing order is a domain event with its own type, which a handler can turn into a 404. A database failure is wrapped with the cause and becomes a 500. The caller never sees a `SQLException`.

## Common mistakes

- `catch (Exception e) {}`, which hides bugs.
- Catching `Exception` where you meant one type, so programming errors are treated as network errors and retried.
- Swallowing `InterruptedException`. Restore the flag with `Thread.currentThread().interrupt()`.
- Using exceptions for ordinary control flow. Building a stack trace is costly.
- Returning from a `finally` block, which discards the exception.

## What interviewers probe

Checked versus unchecked is standard: checked exceptions must be declared or caught, and suit failures a caller can reasonably handle; unchecked ones signal bugs or conditions handled at a boundary. Also be ready to discuss `Error`, such as `OutOfMemoryError`, which you normally do not catch, and how you decide whether a failure is worth retrying.

## Check yourself

**What does try-with-resources do if both the body and `close` throw?** The body's exception is thrown, and the one from `close` is attached to it as a suppressed exception. A hand-written `finally` would usually let the second one replace the first, losing the real cause.

**Should a method that finds nothing throw?** It depends on whether absence is expected. A search that may not match should return an empty `Optional`. Loading an order that must exist, and does not, is a failure worth an exception.

**What should an error message contain?** The operation, the identifiers involved and what was expected, but never passwords, tokens or personal data, since logs are copied widely.

## Before you move on

Take a stack trace with two “Caused by” sections and say which line you would open first: the deepest cause, at the first frame in your own code. Then explain what the outer layers add, namely the operation that was under way.

Finally, decide for your own service which layer logs, which maps to a status code and which retries, so that no failure is logged three times or retried twice.
