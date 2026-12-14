### What this is about
JSON from another service changes over time and can be wrong or huge. Read it so that new fields don't break you and bad documents are rejected clearly. This uses Jackson 3 (`tools.jackson`).

### What you need to know
- `mapper.readTree(json)` gives a `JsonNode` you can inspect.
- `node.path("id").asString("")` returns the default when absent.
- Jackson errors are `JacksonException`: translate them.
- Check the size **before** parsing.

### What you'll do
Run the first cell to write and read a record. Then do the task.

## Task 1
Write `static Event parse(String json)` in `Events`, returning `Event(id, type, amount)`.
- Ignore unknown fields; a missing `amount` is 0.
- Throw `IllegalArgumentException` for: over 1,000 characters, invalid JSON, or a missing or blank `id` or `type`.
