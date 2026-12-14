### What this is about
**Deep Agents** adds planning, a file system and subagents to the agent loop. You require approval for email, then check that an agent really finished.

### What you need to know
- `create_deep_agent(model=..., tools=..., system_prompt=...)`.
- `interrupt_on={"send_email": True}` with `checkpointer=InMemorySaver()` pauses before that tool.
- Agents report success easily: verify the **evidence** (todos, files).

### What you'll do
Run the first cell to see one use a tool. Then do both tasks.

## Task 1
Write `build(model, sent)` returning a deep agent with a tool `send_email(to)` that appends to `sent`, and that pauses for approval before it runs.

**Check expects** approve to send, reject not to.

## Task 2
Write `verdict(result, required)`, where `result` may have `"todos"` and `"files"`.

**Return** a sorted list: `"open: <content>"` for each todo not completed, `"missing: <path>"` for each required file absent, `"empty: <path>"` if it is blank.
