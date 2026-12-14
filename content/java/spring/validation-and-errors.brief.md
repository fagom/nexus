### What this is about
"400 Bad Request" alone doesn't help the caller. Declare the rules on the input type and return errors in the standard **Problem Details** format, without leaking internals.

### What you need to know
- `@NotBlank`, `@Email`, `@Min` on record components; `@Valid` on the parameter turns them on.
- `@RestControllerAdvice` with `@ExceptionHandler` turns exceptions into responses.
- `ProblemDetail.forStatusAndDetail(...)` and `setProperty(name, value)`.
- A failed validation throws `MethodArgumentNotValidException`.

### What you'll do
Run the first cell to see validation messages. Then do the task.

## Task 1
For `POST /users` with `name`, `email`, `age`:
- name not blank, email well formed, age at least 13
- invalid → **400** with property `errors`: the invalid field names, sorted
- `taken@example.com` throws `DuplicateEmail` → **409**
- valid → **201**
