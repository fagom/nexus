## Context as the scarce resource

Language models degrade as their context fills: attention spreads thinner, cost per turn rises, and older details are crowded out. Subagents are a context-management technique before they are anything else. The orchestrating agent keeps a clean, goal-focused context, while workers consume tokens on bulky intermediate material and return a distilled result. The design question is therefore not "which tasks can a helper do?" but "which tasks produce a lot of intermediate data and a small conclusion?" Search, log analysis, test triage, code review and research all fit that shape; step-by-step editing of a single file does not.

## Briefing is the interface

The boundary between parent and helper is a text message in each direction, and its quality determines everything. A good delegation states the goal, the relevant paths and facts the helper cannot discover, the constraints, and the **output contract**: what to return and in what shape. A good helper prompt makes the return explicit (findings as `file:line - problem`, a yes/no with evidence, a bounded list). Treat the return format like an API schema: structured, short and verifiable. When results are weak, the cause is usually a thin brief or an open-ended return, not the model.

## Least privilege for helpers

A helper's tool list should be the minimum for its job. Reviewers and researchers need read tools only; test runners need a narrow shell; editors need edit tools but perhaps in an isolated worktree. This limits damage from errors and from prompt injection in the content the helper reads (a web page or a code comment instructing it to do something). Pair narrow tools with a turn limit and, where relevant, a cheaper model. Remember that plugin-supplied agents have restrictions on hooks, MCP servers and permission modes, which exists precisely so an installed plugin cannot grant itself power.

## Cost and latency

Subagents add overhead: each starts from nothing, so it pays to load context and may re-read files the parent has already read. They run in parallel, which helps wall-clock time but not total tokens. Model choice is the main lever: routing simple, high-volume subtasks to a smaller model can cut cost sharply, as long as quality holds on those subtasks, which has to be measured. Track cost per completed task rather than per call, and watch for orchestrations where several helpers duplicate each other's reading.

## Orchestration patterns

Common shapes include **fan-out and gather** (several helpers investigate separate questions in parallel and the parent merges results), **pipeline** (planner, implementer, reviewer in sequence, each with a different tool set), **specialist routing** (a description-based dispatch to the right helper), and **verifier** (an independent helper checks the work of the first, which is more reliable than self-review because it has no sunk context). Each adds coordination cost, so start with one agent and add helpers only where measurement shows a benefit.

## Decisions and trade-offs

Delegation trades the parent's context cleanliness for loss of shared history and extra tokens. Forks keep history but save no context. Background helpers keep you moving but surface permission questions at awkward times. Strict tool lists improve safety and predictability but may cause the helper to fail on an unforeseen need. A strong model for planning and a small one for execution is cheaper but adds a quality boundary to monitor.

## How it fails

Helpers fail through thin briefs (the task lacked a needed fact), unbounded returns (a wall of text), missing evidence (a conclusion with no path or line), runaway loops (no turn limit), duplicated work, silent skips of malformed definition files, and conflicts when parallel helpers edit the same files. Orchestrators fail by over-delegating trivial work or by trusting a helper's summary without verification.

## In production

Teams keep a handful of well-named project subagents under version control (reviewer, test-runner, researcher), each with a tight tool list, a model chosen by measurement and a documented return format. They set turn limits, use worktree isolation for editing helpers, log subagent start and stop events, and periodically review which helpers are actually used and whether they earn their cost.

## Interview angles

- "Why use subagents?" To keep the main context clean, specialise prompts and tools, and limit privilege.
- "What does a subagent not see?" The parent's conversation, invoked skills and already-read files; only its prompt, the task text and environment details.
- "How is a subagent's model chosen?" Per-call model, then the definition, then the environment variable, then the parent's model; `inherit` means the parent's.
- "How do you make a helper safe?" Minimal tools, denylist applied first, a turn limit, worktree isolation if it edits, and review of its output.
- "When would you not use a subagent?" Small or tightly coupled tasks, or ones needing back-and-forth with the user.
