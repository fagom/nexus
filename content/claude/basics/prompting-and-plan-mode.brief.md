### What this is about
A good request gives Claude a goal, a scope and a way to check its work. You build a mention expander and a prompt linter, then model plan mode: a phase where only read-only tools work, followed by an act phase that starts from the approved plan.

### What you need to know
- Type `@` and a path to include a file; Tab completes the path. A mention is not preceded by a letter or digit, so an email is not a mention.
- Plan mode: `claude --permission-mode plan`. Claude reads and explores, you review the plan, then it acts.
- Restrictions belong in the harness, not in the prompt: remove or stub the tools a phase should not use.
- In the plan phase, a blocked tool call returns an error result and the loop continues.
- `run_loop(model, tools, messages)` is provided in the lab.

### What you'll do
Run the cells to see a prompt and the provided loop. Then do the tasks: expand `@` mentions, find the missing parts of a request, and run a plan phase and an act phase.

## Task 1
Write `expand_mentions(prompt, files)`. Keep the prompt unchanged and append, for each distinct `@path` that exists in `files`, in order of first appearance, a section `\n\n[<path>]\n<content>`. Unknown paths and email addresses add nothing.

## Task 2
Write `request_gaps(prompt)`. Return the missing parts, in the order goal, scope, check. `goal` is missing under four words, `scope` when there is no `@` mention or path, `check` when none of test, tests, run, verify, check, lint, build or passes appears.

## Task 3
Write `plan_then_act(plan_model, act_model, tools, readonly, prompt)`. In the plan phase replace every tool not in `readonly` with a stub returning `not allowed in plan mode`; the final text is the plan. In the act phase run with the real tools, starting from `prompt + "\n\nApproved plan:\n" + plan`. Return `(plan, result)`.
