### What this is about
A support agent that can look up orders and refund them. Refunds move money, so it must never refund twice, must pause for a human, and must leave a record.

### What you need to know
- `@tool` turns a function into a tool; its docstring tells the model what it does.
- `HumanInTheLoopMiddleware(interrupt_on={"refund": True})` pauses before that tool; a **checkpointer** (`InMemorySaver()`) lets it resume.
- `@wrap_tool_call` runs code around every tool execution: `request.tool_call["name"]`, then `handler(request)`.
- Retrying is safe only for **idempotent** actions, ones that are harmless to repeat.

### What you'll do
Run the first cell for two sample orders. Do tasks 1 and 2 in order; task 3 stands alone.

## Task 1
Define the tools `order_status(order_id)` and `refund(order_id)`, put them in `TOOLS`, and keep a list `REFUNDS`.
- `order_status` returns the status, or `"not found"`.
- `refund` appends the id to `REFUNDS` and returns `"refunded <total>"`. An unknown order returns `"not found"`; a repeat returns `"already refunded"` and changes nothing.

## Task 2
Write `build(model, audit)` returning `create_agent(...)` over `TOOLS` with a checkpointer. It pauses before `refund` only, and appends each tool name to `audit` when the tool **actually runs**.

**Check expects** a pause after the status lookup, then a refund only if approved.

## Task 3
Write `call_tool(fn, args, attempts=3, idempotent=True)`, calling `fn(**args)`.
- Success: `{"ok": True, "value": result}`.
- `TimeoutError`: retry up to `attempts` times if idempotent, once only if not; then `{"ok": False, "error": "timeout"}`.
- `ValueError` or `TypeError`: `{"ok": False, "error": "invalid"}`, no retry.
