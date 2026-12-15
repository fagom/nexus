### What this is about
A tool is a function the model can request. Your code runs it, so bad requests must turn into messages, not crashes, and risky tools must check for themselves.

### What you need to know
- `@tool` builds the name, description and argument schema from the function.
- `tool.invoke(args)` validates the arguments and raises if wrong.
- Every requested call needs a `ToolMessage` with its `tool_call_id`; `status="error"` marks failure.
- Check **ownership** inside the tool: the model can be talked into anything.

### What you'll do
Run the first cells to inspect a tool. Then do both tasks.

## Task 1
Write `run_calls(tools, calls)`, calls being `{"name", "args", "id"}`. **Return** one `ToolMessage` per call, in order. An unknown tool or bad arguments give `status="error"` with the reason.

## Task 2
Write `refund(orders, user, order_id, done)`, `orders[id] = {"user", "status", "cents"}`. Check in this order:
| case | return |
|---|---|
| no such order, or not this user's | `"not found"` |
| already in `done` | `"already"` |
| status not `"delivered"` | `"not allowed"` |
| over 5000 cents | `"needs review"` |
| otherwise add to `done` | `"refunded"` |
