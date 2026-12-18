## Why a verification step matters so much

A model cannot observe its own correctness; it can only observe the world. Give it a way to observe (tests, type checks, linters, a running program) and the loop becomes self-correcting: write, run, read the failure, repair. This is the biggest single quality lever in agentic coding, larger than prompt wording. It also shows what makes a codebase easy to work on with agents: fast, deterministic tests, clear error messages, a one-command build, and conventions that tools can check. Investing in those pays off for people and agents alike.

## Context engineering

Prompting is one input to the larger problem of deciding what is in the context. The context is shaped by your request, mentioned and read files, tool results, memory files and tool descriptions. Practical techniques: reference files instead of pasting, let Claude search when you do not know where to look, keep CLAUDE.md short and current, clear the session between tasks, use subagents to keep bulky exploration out of the main context, and compact deliberately. Because attention is not uniform, important constraints belong near the end of the request and in standing instructions, not buried in the middle of long pasted material.

## Plan mode and the principle of least capability

Plan mode is one instance of a general design rule: give the agent only the capabilities the current phase needs. A planner needs to read; an implementer needs to edit and run tests; a reviewer needs to read and comment. Enforcing the split in the harness (by removing tools, or by permission rules) is much more reliable than instructing the model to behave, because instructions can be misread or overridden by injected text in a file, while a missing tool cannot be called. The same principle shapes subagents with restricted tool lists, plugins that declare what they need, and CI jobs that run with read-only credentials.

## Prompt injection and untrusted context

Anything Claude reads, including web pages, issues, dependencies' README files and logs, can contain text addressed to the model. Mentioning a file or fetching a URL brings that text into the context with the same apparent authority as your request. Defences are layered: permissions that require approval for risky actions; deny rules for secrets; a sandbox or restricted network for untrusted work; reading untrusted content in a separate, low-privilege session; and human review of diffs and commands. Be especially cautious when an agent that reads untrusted content also has tools that can send data out.

## Working with long tasks

For work spanning many steps or sessions, externalise state: a plan file, a checklist, a progress log, and commits at natural checkpoints. Keep each unit of work small enough to verify. When a session degrades (repeats itself, forgets constraints), start fresh with a summary written to a file, rather than continuing in a polluted context. Ask for a short recap of decisions made, and save them where the next session will read them.

## Decisions and trade-offs

More upfront specification costs you time and saves rounds of correction; too much specification of *how* removes the model's chance to find a better way. A good balance is to be exact about the outcome and constraints and loose about the method, except where a method is mandated. Planning costs a few minutes and can save hours on large changes, but is wasted on trivial ones. Large contexts give more information and more dilution: include what is needed, no more.

## How it fails

Prompts fail by omission (no scope, so it edits the wrong file), by ambiguity (two plausible meanings, it picks the wrong one), by missing checks (it declares victory untested), by conflicting instructions between the prompt and CLAUDE.md, and by overload (ten tasks in one request). Plan mode fails when the plan is approved without being read, or when the plan looks fine but rests on a wrong assumption that only an experiment would reveal; ask for a small spike in such cases.

## In production

Teams standardise prompts for recurring work (bug reports, reviews, migrations) as templates, slash commands or skills, keep them in version control and review them as they would code. Scheduled and CI prompts are written to be self-contained: they name the inputs, define success, and say what to do with the result. Prompts with long lives get small evals (the evals module later in this track) so that a change of model or wording is caught by tests, not by users.

## Interview angles

- "How do you get reliable results from a coding agent?" Give a clear goal, name the scope, provide a verification command, use plan mode for large changes, and review the diff.
- "Why enforce restrictions in the harness and not the prompt?" Prompts can be misread or hijacked by injected text; a tool that is not available cannot be called.
- "What is the risk of letting an agent read untrusted content?" Prompt injection: text in the content may steer the agent, so combine least privilege, approvals and review.
- "How do you keep a long agent task on track?" Plan file, small verified steps, commits as checkpoints, and fresh sessions with a written summary.
- "What makes a codebase agent-friendly?" Fast deterministic tests, one-command builds, clear errors, enforced conventions, and good docs in CLAUDE.md.
