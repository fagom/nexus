### What this is about
Tools let the model ask your code to act. You lint a tool definition, answer the model's tool calls in exactly the shape the API requires, and validate the arguments it sends before running anything.

### What you need to know
- A tool has `name` (letters, digits, `_`, `-`, up to 64), a `description` that says when to call it, and an `input_schema` of type `object`.
- Every `tool_use` block needs a `tool_result` with the same `tool_use_id`; parallel results go in ONE user message; failures use `is_error`.
- An unknown tool or an exception is an error result, not a crash.
- Tool input is untrusted: check required keys, types (a boolean is not an integer), enum values and extra keys.

### What you'll do
Run the cell to see a definition. Then do the tasks: lint it, answer a response's tool calls, and validate an input against its schema.

## Task 1
Write `validate_tool(tool)` returning the list of problems in the order given.

## Task 2
Write `results_message(response, registry)` returning one user message of results, or `None`.

## Task 3
Write `validate_input(schema, value)` returning sorted error strings.
