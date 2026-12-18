### What this is about
A hook is code the harness runs at a fixed point in Claude Code's loop. You model the three rules that make hooks reliable: how the exit code and JSON become a decision, which decision wins when several hooks answer, and which hooks a matcher selects.

### What you need to know
- A hook gets the event as JSON on stdin and answers with an exit code and optional JSON on stdout.
- Exit 0 allows (and applies any JSON); exit 2 blocks, with stderr as the reason; any other code is a non-blocking error unless `onFailure` is `block`.
- Stdout counts as JSON only when the whole text is one JSON object.
- The decision for PreToolUse is `hookSpecificOutput.permissionDecision`: `allow`, `deny`, `ask` or `defer`.
- With several hooks, deny beats defer, which beats ask, which beats allow.
- A matcher of letters, digits, `_`, `-`, spaces, `,` and `|` is an exact name or list; anything else is an unanchored regular expression.

### What you'll do
Run the cell to see an event. Then do the tasks: turn exit codes and output into an outcome, combine decisions from several hooks, and decide whether a matcher selects a tool.

## Task 1
Write `hook_outcome(exit_code, stdout, stderr, on_failure="continue")` returning `(outcome, reason)` with the rules above.

## Task 2
Write `combine(decisions)` returning the winning decision, `allow` for an empty list.

## Task 3
Write `matcher_matches(matcher, tool)` following the three matcher rules.
