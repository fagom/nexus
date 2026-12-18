## What is actually sent each turn

Each trip round the loop sends the model the **system prompt** (Claude Code's own instructions, tool descriptions, and your memory files such as CLAUDE.md), the **conversation so far** (every earlier prompt, reply, tool call and result), and any new user content. The tool descriptions are part of the cost: every available tool, including each MCP tool, adds text to every request, which is why a very long tool list makes every request slower and more expensive. Prompt caching lets the stable prefix (system prompt, tools, early conversation) be reused at a discount, so the order matters: stable content first, volatile content last. Changing a tool list or an early part of the conversation invalidates the cache from that point on, which is why mid-session edits to memory files or tool sets cost more than appending.

## Agent loop design in general

The loop has four design decisions that every agent framework answers, and Claude Code's answers are instructive. **What does the model see?** A rendered conversation plus tools. **Who executes?** The harness, never the model, which is the root of the permission model: the model can only ask. **What counts as done?** A reply without tool calls. **What stops runaway work?** Turn and budget limits, interruption by the user, and timeouts on tools. Other designs differ (planner-executor splits, graph-based flows), but a plain loop with good tools has proven very hard to beat, and it is what the lab implements.

## Tool results as the main error channel

Returning errors as results turns every failure into a recovery opportunity, but it also means a harness must guard against **error loops**: a model retrying the same failing call forever. Mitigations are turn limits, deduplicating identical failing calls, and giving the model enough information in the error to change approach. It also means tool output is **untrusted input** from the model's perspective: a file or web page the agent reads can contain text that looks like instructions. Prompt injection through tool results is the central security problem of agents, and the reason permissions, sandboxing and review matter (the next lessons).

## Context management

When the context nears its limit the harness can **compact**: summarise older turns and continue with the summary, which keeps the session alive at the price of detail. Compaction is lossy, so durable facts belong in CLAUDE.md or files, not only in the conversation. Subagents (a later lesson) give a different tool: a side task runs in a separate context and returns only a summary, protecting the main context from large intermediate output. Long sessions also benefit from checkpoints in the form of git commits, plans written to a file, and a habit of restarting with a clear brief.

## Sessions, worktrees and parallelism

Sessions are stored locally and keyed by project directory, which is why `--continue` is directory-scoped. Running several sessions at once against one working tree is risky, since each assumes it owns the files; separate worktrees remove the conflict at the cost of disk and a setup step per checkout. Background sessions and scheduled runs add a further need: durable state, so a task can be inspected and resumed. The practical rule is one writer per working tree.

## Decisions and trade-offs

Autonomy trades speed against control. Letting the loop run with few prompts finishes tasks quickly and risks unreviewed changes; asking for every action is safe and slow enough that people start approving blindly, which is the worst of both. The usual middle path is to allow read-only and test commands, ask for edits and anything external, and review the final diff. Interactive use trades flexibility for supervision, while print mode trades supervision for automation and therefore needs tighter policy, budgets and output checks.

## How it fails

Typical failures are not the model being wrong about syntax. They are **context failures**: it never read the relevant file and guessed; the context filled with noise and it forgot an earlier constraint; or it solved a different problem from the one you meant because the request was vague. Loop failures include retrying a failing approach, editing the same lines repeatedly, and declaring success without running the check. The remedies are the habits in this lesson: point to files, give a verification command, keep sessions short, and read the diff.

## In production

Teams use Claude Code interactively for development and in print mode for repeatable jobs: code review comments, changelog drafts, migration scripts, issue triage. Production use needs the same controls as any automation: a pinned version, a defined permission policy in settings, an explicit budget and turn limit, secrets kept out of the environment it can read, logging of what it did, and a human approval step before anything is merged or deployed. Treat the output as a proposal from a capable but fallible colleague.

## Interview angles

- "Describe how an agentic coding tool works." A loop: send conversation and tool descriptions to the model, execute requested tools, append results, repeat until a reply has no tool calls.
- "Why return tool errors to the model instead of raising?" They are feedback; the model can adapt. Raising kills a recoverable situation.
- "What bounds an agent loop?" Turn limit, token or dollar budget, timeouts, and human interruption.
- "What is in the context on every turn?" System prompt, tool descriptions, memory files, and the whole conversation including tool results.
- "How do you run it safely in CI?" Print mode with an explicit permission policy, a budget cap, least-privilege credentials, and review before merge.
