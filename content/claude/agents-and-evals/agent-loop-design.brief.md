### What this is about
An agent is a loop that must be able to end. You write the guard that counts turns, tokens and repeated calls, the loop that returns an explicit status, and a gate that asks before risky tools run.

### What you need to know
- A loop needs four exits: finished, turn limit, budget and stuck.
- Identical calls are the same tool with the same input, whatever the key order.
- The guard reports `stuck` before `budget`, and `budget` before `turn_limit`.
- A declined risky tool must not run, and still needs a `tool_result` with `is_error`.

### What you'll do
Run the cell to see the helpers. Then do the tasks: write the guard, run the loop with it, and add approval for risky tools.

## Task 1
Write the class `LoopGuard(max_turns=10, max_tokens=50000, max_repeats=3)` with `check(tokens, calls)`.

## Task 2
Write `run(call_model, registry, prompt, guard)` returning `(status, text, turns)`.

## Task 3
Write `run_with_approval(call_model, registry, prompt, guard, risky, approve)`.
