### What this is about
Graders decide pass or fail. You write a regex grader with three match modes, a tool order check, and a files-created check, each returning a reason.

### What you need to know
- Prefer deterministic graders; use `llm` and `baseline` only for what code cannot see.
- `tool_order` compares the first matching `before` and `after` calls.
- `file_exists` counts only files created during the run.

### What you'll do
Run the cell to see a trace and a final message. Then do the tasks.

## Task 1
Write `regex_grader(text, pattern, flags, match)`.

## Task 2
Write `tool_order_ok(trace, before, after)`.

## Task 3
Write `file_exists_grader(created, pattern, exists)`.
