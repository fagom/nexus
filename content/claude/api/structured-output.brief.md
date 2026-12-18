### What this is about
A schema makes the model's reply valid JSON of a declared shape, but a guarantee of shape is not a guarantee of correctness. You lint a schema against the API's limits, parse a reply in the right order of checks, and retry with feedback.

### What you need to know
- Objects need `additionalProperties: false`; `minimum`, `maximum`, `multipleOf`, `minLength` and `maxLength` are not supported by the API, and neither are recursive schemas.
- Check `stop_reason` before parsing: `refusal` and `max_tokens` can leave output that does not match.
- A refusal is not retried.

### What you'll do
Run the cell to see a schema and a validator. Then do the tasks: lint a schema, parse a reply safely, and retry until valid.

## Task 1
Write `check_schema(schema)` returning problems with paths such as `$.age`, `$[]` and `$|0`.

## Task 2
Write `parse_output(response, schema)` returning `(ok, value)`.

## Task 3
Write `retry_until_valid(call, schema, attempts=3)` returning `(value, calls)`.
