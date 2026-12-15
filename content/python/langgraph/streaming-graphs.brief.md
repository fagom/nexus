### What this is about
Users should see progress while a graph works. It can stream both state updates and your own messages, and relaying them to a browser needs care.

### What you need to know
- `get_stream_writer()` sends custom data from inside a node.
- `app.stream(input, stream_mode=["updates", "custom"], version="v2")` yields `{"type", "data"}`.
- `updates` data is `{node name: changes}`.
- Never forward internal state to a client, and stop when they leave.

### What you'll do
Run the first cell to see both kinds of chunk. Then do both tasks.

## Task 1
Write `run(app, n)`, using **one** stream: return `(list of progress numbers, final n)`.

## Task 2
Write `relay(events, send, cancelled)`, events being `(kind, data)`.
- Send only `"progress"` and `"token"` events.
- Check `cancelled()` before reading each event, and read no further once true.
- End with exactly one `("end", status)`: `"ok"`, `"cancelled"` or `"error"` (the events raised).
