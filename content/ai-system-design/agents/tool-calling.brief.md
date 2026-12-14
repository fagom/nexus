### What this is about
When a model "uses a tool", it only writes a name and some arguments. **Your code** decides whether to run it. The arguments can be wrong or hostile, and one bad call must not crash the program.

### What you need to know
- A tool has a **schema** describing its arguments; **Pydantic** models do this and validate.
- `Schema(**args)` raises `ValidationError`; `e.errors()` lists the field (`loc`) and message (`msg`).
- Errors are returned **to the model** as data, so it can correct itself.
- In Python, `True` is an `int`: check for booleans separately.

### What you'll do
Run the first cell to see a `Transfer` schema with limits. Then do both tasks.

## Task 1
Write `dispatch(registry, name, args)`, where `registry[name] = (Schema, function)`.
- Validate `args` with the schema and call the function with the **validated** values (`parsed.model_dump()`).
- Success: `{"ok": True, "result": ...}`.
- Unknown tool, invalid arguments, or an exception from the function: `{"ok": False, "error": "..."}`.
- For invalid arguments the message must name the field.

## Task 2
Write `check_args(spec, args)` without Pydantic. `spec` is `{name: (type, required)}`.

**Return** a sorted list of problems, empty if none:
- `"missing x"` for an absent required argument
- `"unknown x"` for one not in the spec
- `"type x"` for the wrong type (a bool does not count as an int)
- `"too long x"` for a string over 200 characters
