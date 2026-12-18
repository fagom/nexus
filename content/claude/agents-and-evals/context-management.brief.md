### What this is about
Long runs fill the context window with old tool output. You clear stale tool results, compact the early history without orphaning a tool call, and build a memory store that refuses unsafe paths.

### What you need to know
- Clearing replaces a tool result's content but keeps the block and its `tool_use_id`.
- A cut in the history must not separate a `tool_result` from its `tool_use`; move it earlier until the first kept message is from the assistant.
- Edits to earlier content change the cached prefix, so do them in batches.
- A memory tool takes paths from the model, so reject absolute paths and `..` segments.

### What you'll do
Run the cell to see a history. Then do the tasks: clear old results, compact, and write the memory class.

## Task 1
Write `clear_old_tool_results(messages, keep=2, placeholder="[cleared]")` returning a new list.

## Task 2
Write `compact(messages, summarize, count, threshold, keep_last=4)`.

## Task 3
Write the class `Memory` with `write`, `read` and `list`, and the path rules above.
