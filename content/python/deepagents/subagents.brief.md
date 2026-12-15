### What this is about
A **subagent** does one job with a fresh context: it sees only the brief it was given, and returns a report. That keeps the main agent focused. A report can still be wrong.

### What you need to know
- A subagent is `{"name", "description", "system_prompt"}`, passed as `subagents=[...]`.
- The main agent calls it through the `task` tool; the description tells it when to.
- The subagent does **not** see your conversation.
- Check claims in a report against the real files.

### What you'll do
Run the first cell to watch a delegation. Then do both tasks.

## Task 1
Write `specialists()` returning two dicts named `"researcher"` then `"reviewer"`. The reviewer's system prompt starts with `"You review"`.

**Check expects** the reviewer to receive the brief, not the user's original message.

## Task 2
Write `accept(report, files)`. Report lines look like `path:line: problem` (the problem may contain colons).

**Return** `(path, line, problem)` for lines whose path is in `files` and whose line number exists in that file. Ignore everything else.
