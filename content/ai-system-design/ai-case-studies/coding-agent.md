## Questions to ask first

Which tasks, how large are the repositories, what may the agent execute or change, and who reviews the result?

## 1. Requirements

**Functional**

- Take a task (an issue or instruction), work in the repository, run tests and open a pull request.
- Report what was done and what was not.

**Non-functional**

- Thousands of tasks a day; each takes minutes to an hour.
- **Never leak secrets or push to main.**
- Success is measured by **merged pull requests**, at acceptable cost per task.

## 2. Estimates

- 5,000 tasks/day × ~15 minutes = ~50 sandboxes running on average, perhaps 300 at peak.
- A task might take 30–80 model calls with large contexts: ~2M input and 50k output tokens. Most input repeats, so **prompt caching** changes the economics by several times.

## 3. High-level design

1. A **task queue** receives issues.
2. A **scheduler** starts one ephemeral **microVM** per task with a fresh checkout and toolchain caches.
3. An **orchestrator** runs the agent loop outside the sandbox: model → tool call → execute in the sandbox → observation.
4. State is **checkpointed** after each step so tasks resume after failures.
5. The result is a branch and a pull request; CI runs; a human reviews.

## 4. Tools

`search`, `read_file`, `edit_file`, `run_command`, `run_tests`, `show_diff`, `open_pull_request`. Compact outputs matter: truncate long logs, keep the failing part, and save full output to a file.

## 5. Deep dive: context

A repository doesn't fit in the window.

- Start with a repository map and instructions file.
- Search for what's needed instead of loading everything.
- Keep a **plan and progress file**, and compact older turns when the window fills.
- Delegate broad exploration to sub-agents that return summaries.

## 6. Deep dive: verification

The agent must get evidence, not just believe it's finished.

- Reproduce the problem first where possible.
- Run tests, linters and type checks; add a test for the change.
- Watch for **gaming**: deleting or weakening tests to get green. Flag test changes for reviewers.
- Limit steps, tokens and wall time; on failure, report honestly with the partial diff.

## 7. Security

- Sandbox with no production secrets; **egress allow-list** (package mirror and code host).
- A short-lived token scoped to one repository: push to its own branch and open a PR, nothing else.
- Issue text, comments and repository files are untrusted and may carry injected instructions; the sandbox limits what they can achieve.
- Branch protection enforced by the code host, not by the prompt.
- Audit every command.

## 8. Evaluation

A private benchmark of past real issues with **hidden tests**: resolve rate, cost and time per task. In production: merge rate, review comments, reverts. Run the benchmark on every prompt, model or tool change.

## 9. Operations

Warm sandbox pools and dependency caches cut start-up time; queue with per-team fairness; budgets per team; a way to stop a task; traces for debugging.

## 10. Staff-level concerns

Which tasks are a good fit, the reviewer's time as the real bottleneck (small, well-explained diffs), code ownership and accountability, and adoption measured by engineering outcomes rather than PR counts.

## In production

Anthropic has written about managing what a long-running agent holds in context: compaction, structured note-taking and sub-agents, with tools that fetch information when needed. See [Effective context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents). Durable execution engines such as [Temporal](https://docs.temporal.io/workflows) show how a long task survives a process crash by replaying recorded history.

## Worked capacity

A task of 40 model calls with a context growing to 100k tokens reads about 2M input tokens. With most of the prefix cached the cost falls several-fold. 10,000 concurrent tasks need 10,000 sandboxes, so startup time and idle cost matter as much as model cost.

## API and data model

```
POST /tasks {repo, instruction} → task_id     GET /tasks/{id}/events (stream)
task(id, state, budget)   step(task_id, n, kind, input, output, tokens)   approval(step_id, by)
```

## Deep dive: editing files reliably

Ask for targeted replacements of exact text rather than whole-file rewrites; fail loudly if the text does not match, so the agent re-reads instead of corrupting the file.

## Deep dive: knowing it is done

Require a check the agent cannot argue with: build, tests, linter, and a reproduction of the bug. Watch for the shortcuts: deleting a failing test, special-casing its input, or catching and ignoring the error. Diff review should flag changes to tests.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Loops on the same error | burns budget | detect repeats, stop and report |
| Destructive command | damage | sandbox, approval, no production access |
| Instructions in repository text | misuse | treat as data, restrict network |
| Worker crash | lost progress | checkpoint each step |

## Rollout and cost

Evaluate on a fixed set of tasks with hidden tests, reporting solve rate, cost and unsafe actions. Release to low-risk repositories first and require human review of every change.

## Debugging a failed task

Read the trajectory. Most failures fall into a few classes: the agent never found the relevant code, misread the task, edited the right place incorrectly, verified nothing and declared success, or looped on a failing command. Count them over many runs, because one dramatic failure suggests the wrong fix. Store the full transcript, the diff, command output and the environment image version so that a run can be reproduced. An environment difference, such as a missing dependency or no network, is often blamed on the model.

## Protecting the codebase and the company

Run each task in an isolated, disposable environment with no production credentials, restricted network egress and resource limits. Treat repository files, issue text and web pages as untrusted: any of them can contain instructions. The valuable actions (pushing, merging, deploying, running migrations) need explicit human approval. Deliver work as a reviewable change with a summary of what was done, what was tested and what was not. Scan diffs for secrets and for modifications to tests or CI configuration that would make a failing change appear to pass.

## Measuring usefulness

Benchmarks of solved issues are a starting point and can be gamed or contaminated. Measure on your own tasks: the share of changes merged, the review effort they needed, reverts afterwards, time and cost per merged change. A change that passes tests and takes a reviewer an hour to untangle has negative value. Ask reviewers to label why they rejected a change, and feed those into the evaluation set.

## Cost and latency

A long task sends the growing context many times, so cache the stable prefix, summarise old tool output, and fetch file sections rather than whole files. Use smaller models for search and routine steps where evaluation shows no loss. Set budgets and stop with a useful partial result and a clear statement of where it got stuck.

## Arguing autonomy

More autonomy saves attention when the task is well specified and verifiable, and wastes it when the agent solves the wrong problem thoroughly. Offer a plan for review on large or ambiguous tasks, and let small, testable ones run unattended. The design decision is where the human is asked, not whether.

## Harder follow-ups, answered

**The tests pass but the change is wrong. How do you reduce that?** Ask the agent to write a failing test that captures the request before fixing it, have a separate review step with fresh context read the diff against the task, run the wider suite and linters, and flag changes to existing tests for human attention. None of these proves correctness, so keep the human review and make it easy with a short summary.

**The repository is enormous. How does it find the right place?** Search tools (text, symbols, references) driven by the model work well, supplemented by an index for conceptual queries and by repository notes describing the layout and build commands. Measure how often the first files read were the ones finally changed.

## The two-minute answer

"The agent is a loop: read the task, explore the repository with search and file tools, plan, edit, run tests and linters, and repeat until verified or out of budget, then hand back a reviewable change. It runs in a disposable sandbox with no production secrets and limited network, treats repository and web text as untrusted, and needs approval for anything consequential. Reliability comes from verification, so a failing test written first is worth a great deal. Context is managed by reading only what is needed and compacting old output; cost by caching the stable prefix and using small models for routine steps. I measure merged changes, review effort and reverts, not just benchmark scores, and classify failures from stored trajectories. The open risk is a change that passes checks and is still wrong, so a human review remains."

## What interviewers look for

- **Mid level:** an LLM with tools that edits code.
- **Senior:** sandboxing, the loop with tests, context management, limits.
- **Staff:** security model, evaluation, cost, checkpointing and the human review workflow.
