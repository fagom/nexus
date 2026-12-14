## 1
`record CreateOrder(@NotBlank String sku, @Min(1) @Max(100) int qty, @Email String contact) {}` states the rules next to the data. Annotations cover shape and range. Rules that need the database, such as whether the SKU exists, belong in the service.

## 2
`create(@Valid @RequestBody CreateOrder body)` triggers the checks during binding; a failure throws `MethodArgumentNotValidException`. Without `@Valid` the annotations are silently ignored, a mistake worth covering with one test that posts a bad body and expects 400.

## 3
A `@RestControllerAdvice` turns that exception into a 400 `ProblemDetail` listing `qty: must be at least 1`. Unexpected errors become a plain 500 with a correlation ID, while the stack trace goes to the log. Returning exception messages can leak table names and queries.
