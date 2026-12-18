### What this is about
Hooks run your code on events. You match tool names, write a guard that answers with an exit code and a message, and merge hook sources.

### What you need to know
- A matcher is a whole-name regular expression; empty or `*` matches all.
- Exit 0 allows, exit 2 blocks and its standard error goes to Claude.
- Hooks from the manifest and `hooks.json` merge; state belongs in the data directory.

### What you'll do
Run the cell to see a sample event. Then do the tasks.

## Task 1
Write `matches(matcher, tool)`.

## Task 2
Write `guard(event)` returning `(exit_code, stderr)`.

## Task 3
Write `merge_hooks(a, b)` without changing either input.
