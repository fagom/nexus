## Going deeper

Constraints on nested objects need `@Valid` to cascade, and constraints on method parameters need `@Validated` on the class or Spring's built-in method validation. Groups let one class validate differently for create and update, though separate request records are usually clearer. Custom constraints keep domain rules reusable. Malformed JSON fails before validation and needs its own handler to avoid a confusing reply.

## Harder questions, answered

**Should uniqueness be a validator?** A check can give a friendly message, but only a database constraint is correct under concurrency; translate its violation to 409.

**What status for a valid request that breaks a business rule?** 409 for a conflict with current state or 422 for an unprocessable instruction; pick one convention and document it.

## A worked example

```java
@RestControllerAdvice
class ApiErrors {
    @ExceptionHandler(MethodArgumentNotValidException.class)
    ProblemDetail invalid(MethodArgumentNotValidException e) {
        var p = ProblemDetail.forStatus(400);
        p.setTitle("Invalid request");
        p.setProperty("errors", e.getFieldErrors().stream()
            .map(f -> f.getField() + ": " + f.getDefaultMessage()).toList());
        return p;
    }

    @ExceptionHandler(OutOfStock.class)
    ProblemDetail soldOut(OutOfStock e) {
        return ProblemDetail.forStatusAndDetail(HttpStatus.CONFLICT, "Item is sold out");
    }
}
```

All error shapes are decided in one file. All validation errors are returned together, so the user fixes them in one pass.

## Common mistakes

- Missing `@Valid` on a nested object, which is then not checked.
- `@NotNull` where a blank string should also fail.
- A primitive `int` for a required field, so a missing value silently becomes 0.
- Catching `Exception` and returning 200.
- Returning stack traces or SQL messages.

## What interviewers probe

Where should validation happen? At the boundary for shape and range, in the domain for business rules, and in the database for what must never be violated, such as uniqueness, because application checks race. Expect a question on error design: stable machine-readable codes, a human message, a correlation ID, and no internal detail. Also say which errors are retryable, so clients do not hammer you with requests that can never succeed.

## Check yourself

**Why is a check-then-insert for a unique email unsafe?** Two requests can both find nothing. Put a unique constraint on the column and translate its violation into a 409.

**400 or 422?** Both are used for invalid input. Pick one and be consistent; what matters is that the body says which field failed and why.

## Practice

Send an empty body, a body with the wrong types, a negative quantity, a very long string and a duplicate email, and look at each response. Every one should be a 4xx with a message a client developer can act on, and none should expose a class name or a query.

Add a custom constraint, such as a valid SKU format, with its annotation and validator, and test it directly. Then decide on a stable error code for each failure, so that clients can branch on the code and you can improve the wording freely. Record unexpected errors with their correlation ID and show only that ID to the user, who can quote it to support.

## In one minute

Check shape and range at the boundary with annotations and `@Valid`, business rules in the service and uniqueness with a database constraint. Turn every failure into one consistent error shape with a stable code, a correct status and no internal detail. Return all field errors together, and log unexpected failures with an ID the caller can quote to support.

Test bad input as deliberately as good input, since clients and attackers will send it, and keep the messages useful to the person who has to fix the request. A clear error is part of the interface.

## One more question

**Should the message be translated?** Return a stable code and let the client choose the words for its users. The server message is for developers reading logs and responses.
