### What this is about
A wrong setting should stop the application at start-up, not fail at 3 a.m. Binding settings to a typed record lets you validate them in one place.

### What you need to know
- `@ConfigurationProperties("payments")` binds `payments.*` onto the record.
- `@DefaultValue("3")` applies when a value is absent.
- A compact constructor can reject bad values.
- Text such as `500ms` binds to a `Duration`.

### What you'll do
Run the first cell to see settings bound. Then do the task.

## Task 1
In `record Payments(Duration timeout, int retries)`:
- default `retries` to 3
- throw `IllegalArgumentException` if `timeout` is missing, zero or negative
- throw it if `retries` is outside 0 to 5
