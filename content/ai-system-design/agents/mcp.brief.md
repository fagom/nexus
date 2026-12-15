### What this is about
The **Model Context Protocol** lets any AI app use tools from any server. Underneath it is request and response messages in JSON. You build the server side by hand, then defend against a server that changes its tools after you approved them. This is a simplified teaching model.

### What you need to know
- **JSON-RPC** requests carry `jsonrpc`, `id`, `method` and `params`; the reply repeats the `id` with `result` or `error`.
- A tool failing is a **result** with `isError: true`; an unknown method is a protocol **error**.
- A tool's **description** goes into the model's prompt, so changed text can carry instructions.
- A **hash** of the sorted JSON detects any change.

### What you'll do
Run the first cell for the server's `TOOLS`. Then do both tasks.

## Task 1
Write `handle(line)`: JSON string in, JSON string out.
- `tools/list`: `result = {"tools": [{"name", "description", "inputSchema"}, ...]}` (never the function).
- `tools/call`: run `params.name` with `params.arguments`; `result = {"content": [{"type": "text", "text": str(value)}], "isError": False}`. An unknown tool or missing argument gives the same shape with `isError: True`.
- Any other method: `error = {"code": -32601, "message": "Method not found"}`.

## Task 2
Write `audit(approved, offered)`, both `{name: {"description", "schema"}}`.

**Return** `(usable, needs_review)`, two sorted lists. A tool is usable only if it is in `approved` and unchanged (key order does not matter). New or changed tools need review. Removed tools appear in neither.
