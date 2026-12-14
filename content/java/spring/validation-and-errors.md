## Bean Validation

Annotate record components with `jakarta.validation` constraints and the parameter with `@Valid`. A failure raises `MethodArgumentNotValidException`, whose binding result lists field errors.

## One place for errors

`@RestControllerAdvice` with `@ExceptionHandler` methods maps your domain exceptions to statuses and returns `ProblemDetail`. Unknown exceptions become a generic 500, logged with a correlation id.

## Decisions and trade-offs

- **Error codes:** give each failure a stable code clients can branch on; messages may change.
- **How much detail?** Enough to fix the request. Not whether an account exists, not internals.

## How it fails

- Validation only in the browser.
- A catch-all that turns every error into 200 or 400, hiding outages from monitoring.
- No size limits, so a valid-looking request is enormous.
- Echoing user input into an HTML error page.

## In production

Count 4xx and 5xx separately: a spike in 400s after a release often means you broke the contract. Include a request id in every error body and in the logs so support can join them.
