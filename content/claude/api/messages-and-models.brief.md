### What this is about
Every use of Claude through the API is a request to one endpoint and a reply of typed blocks. You build and validate a request, branch on `stop_reason` as the first thing you check, and continue a reply that was cut off.

### What you need to know
- A request needs `model`, `max_tokens` and `messages`; `system` is optional; the first message must be from the user.
- The reply `content` is a list of blocks, so join every `text` block rather than reading the first one.
- `stop_reason` values: `end_turn`, `stop_sequence`, `tool_use`, `max_tokens`, `refusal`, `pause_turn`.
- The API is stateless: you resend the history each time and append the assistant's content unchanged.

### What you'll do
Run the cell to see a reply. Then do the tasks: build a validated request, handle each stop reason, and continue a truncated reply.

## Task 1
Write `build_request(model, turns, max_tokens, system=None)` with the validation rules in the lab.

## Task 2
Write `handle(response)` returning an action and the joined text, raising on an unknown stop reason.

## Task 3
Write `complete(call, messages, max_continues=3)` returning the joined text and the number of calls.
