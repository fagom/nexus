### What this is about
`create_agent` runs the tool loop for you. **Middleware** lets you step in, for instance to stop a dangerous tool. You also write a loop with limits yourself.

### What you need to know
- `@wrap_tool_call` wraps each execution: `request.tool_call` has `name` and `id`.
- Call `handler(request)` to run it, or return your own `ToolMessage` to prevent it.
- Every agent needs a step limit and a way to notice it repeats itself.

### What you'll do
Run the first cell to see an agent answer with a tool. Then do both tasks.

## Task 1
Write middleware named `guard`: for `delete_user`, return a `ToolMessage` with content `"blocked"` and do not run it. All other tools run.

## Task 2
Write `run(model, tools, max_steps)`. `model(history)` returns `("final", text)` or `("tool", name, arg)`.
- Append `(name, result)` to history; an unknown or failing tool appends `(name, "error")`.
- Return the final text.
- Return `"gave up"` after `max_steps` model calls, or when the same name and argument is requested a third time.
