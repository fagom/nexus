### What this is about
When an agent is slow or wrong, logs don't show which step did it. A **trace** records each step as a **span** with timing and attributes, nested as they ran.

### What you need to know
- `with tracing.tracer.start_as_current_span("name") as span:` opens a span.
- `span.set_attribute(key, value)` records details.
- A span's **self time** is its duration minus its children's, which shows where time really went.

### What you'll do
Run the first cell to see the trace of an agent run. Then do both tasks.

## Task 1
Write `retrieve(query)` returning the entries of `DOCS` containing `query`, inside a span named `"retrieve"` with attributes `"query"` and `"hits"` (the count).

## Task 2
Write `slowest(spans)`, spans being `{"id", "parent", "name", "ms"}`. **Return** the name with the largest self time (`ms` minus its direct children's). The first wins a tie; `None` for no spans.
