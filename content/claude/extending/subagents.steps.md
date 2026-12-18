## 1
### A subagent is a specialised helper in its own context

Imagine asking Claude to "find every place we construct a database session and tell me which ones forget to close it". To answer, Claude reads dozens of files and runs many searches. All of that reading lands in your conversation, so by the time you get the answer, your context window is full of file contents you will never need again, and the next request starts from a cluttered, expensive state. A **subagent** is the fix: a helper that does the noisy work in a **separate context window** and hands back only the conclusion.

Each subagent has its own system prompt, its own list of tools, optionally its own model, and its own permission behaviour. From the documentation: it runs "in its own context window with a custom system prompt, specific tool access, and your permission rules." It starts fresh: **it does not see your conversation history, the skills you have already invoked or the files Claude has already read.** It receives the task text Claude writes for it, its own prompt, and basic environment details such as the working directory. When it finishes, the parent receives its final message, a summary. The first diagram node is you; the second is the helper's separate window.

Three reasons to use one:

1. **Protect the main context.** Exploration, log reading and test output stay out of your conversation.
2. **Specialise.** A reviewer with a strict prompt and read-only tools behaves more consistently than a general assistant that has been asked nicely.
3. **Limit power.** A helper that can only read cannot accidentally edit, and one running a cheaper model costs less for simple work.

#### Built-in subagents

Claude Code ships with some, which is why you may already have used subagents without noticing. From the documentation: **Explore** is "a fast agent optimized for searching and analyzing codebases" with read-only tools; **Plan** gathers context for planning mode; **general-purpose** has every tool available to subagents. There are also small helpers for the status line, answering questions about Claude Code and fetching web pages. Explore and Plan start without your CLAUDE.md and the git status snapshot, one more way they keep their context small.

#### A subagent is a file

Custom subagents are Markdown files with front matter, and the body is the system prompt:

```text
---
name: code-reviewer
description: Reviews diffs for bugs and style. Use proactively after code changes.
tools: Read, Grep, Glob
model: sonnet
---
You review code. Report only real problems, each with file and line. Do not edit files.
```

Where it lives decides who has it. The documented locations, **highest priority first**: managed settings (organisation-wide), the `--agents` command-line flag (JSON, this session only, not saved), `.claude/agents/` (this project), `~/.claude/agents/` (you, every project) and finally a plugin's `agents/` folder. Folders are scanned recursively, and identity comes from the `name` field, **not the path**. Claude Code watches these folders, so a new file is available within seconds. When two files share a name, the higher location wins, which lets a project override a personal agent or a plugin's default.

#### The front matter

Only two fields are required, and the rest are optional levers:

- `name`: the unique identifier, at most 256 characters, and it **cannot contain a colon** (colons are reserved for plugin namespacing). It is also what hooks receive as `agent_type`.
- `description`: when Claude should delegate to it.
- `tools` and `disallowedTools`: the tool list (next step).
- `model`: `sonnet`, `opus`, `haiku`, a full model id, or `inherit`.
- `permissionMode`, `maxTurns`, `effort`, `color`, `background`.
- `skills`: skills whose full content is injected at startup.
- `mcpServers`, `hooks`, `memory` (`user`, `project` or `local`), `isolation: worktree`.

Field names are camelCase and must match exactly; **unknown fields are ignored without an error**, so a misspelling such as `disallowedtools` silently does nothing. A file is skipped altogether when it has no `name`, the opening `---` is not the first line, the name starts with `-`, contains a colon or is too long, there is a name but no description, or the YAML does not parse.

The first lab task, `parse_agent`, enforces those skip rules. It returns `None` for any file Claude Code would skip, and otherwise a record where `tools` is `None` when the field is absent (meaning "inherit") and a list when present. That difference matters: an absent `tools` field gives the helper **every** tool available to subagents, while an empty or short list narrows it.

**Try it.** Write `parse_agent` and check that `name: a:b` is rejected. Why would Claude Code reserve the colon? (Plugin skills and agents are namespaced as `plugin:name`.)

## 2
### Resolution: which model, which tools

When Claude decides to delegate, or you ask it to, two questions need an answer: **which model** runs the helper, and **which tools** it may use. Both have fixed, documented rules, and the lab implements both. The second diagram node is the resolution step.

#### Which model runs the subagent

From the documentation, the first rule that applies wins:

1. The **per-invocation** `model` parameter Claude passes when it calls the subagent (an alias only).
2. The definition's **`model`** field. The value `inherit` means "use the main conversation's model".
3. The **`CLAUDE_CODE_SUBAGENT_MODEL`** environment variable.
4. The **main conversation's model**.

Two details deserve a second look. First, `inherit` is a *value*: it stops the search and returns the main model, so `inherit` in the file beats the environment variable. Second, to force one model on every subagent, you set `CLAUDE_CODE_SUBAGENT_MODEL` **and** `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1`; without the force flag the per-call and definition settings still outrank the variable. The second lab task, `resolve_model`, is these four lines of precedence, and the check pins the `inherit` case, which people get wrong.

Why would you set the model at all? A reviewer that reads and reports can often use a smaller, cheaper model; a planner may deserve the strongest one. Choose per role and **measure** quality on your own tasks (the evals module shows how) rather than assuming smaller is fine.

#### Which tools it can use

By default a subagent inherits the tools available to subagents, including MCP tools. You narrow that with two fields:

- `tools`: an allowlist. Comma-separated or a YAML list.
- `disallowedTools`: a denylist. **It is applied first**, and `tools` is then resolved against what remains.

So an agent with `tools: Bash` and `disallowedTools: Bash` ends up with nothing, because the deny removes Bash before the allow is read. That is the same instinct as the permission system: removal wins. MCP tools can be named by pattern: `mcp__github__*` selects every tool of one server, and listing `mcp__github` in `disallowedTools` withholds that server's tools. Some tools are removed from every subagent regardless: interactive ones such as asking you a question, and plan-mode controls. For a main-thread agent, `tools: Agent(worker, researcher)` limits which subagent types it may spawn. The third lab task, `effective_tools`, applies deny first then allow, with `*` wildcards, and returns the survivors in the original order.

A tool list is a **security boundary you control cheaply**. A code reviewer needs `Read`, `Grep` and `Glob`; it has no business holding `Bash` or `Edit`. Giving it less means a confused or manipulated helper cannot do much harm, and it makes the helper's behaviour simpler to predict.

#### Permission mode and the rest

`permissionMode` sets the helper's baseline (default, acceptEdits, auto, dontAsk, bypassPermissions, plan), but be careful: it is ignored for **plugin-provided** subagents, as are `hooks` and `mcpServers`, so a plugin cannot sneak in a permissive helper. `maxTurns` limits the loop and returns partial output when reached, which prevents a runaway helper. `isolation: worktree` runs the subagent in a temporary git worktree (see the Git track), so its edits cannot clash with yours.

#### Persistent memory

A subagent can keep notes across runs with `memory`: `user` (`~/.claude/agent-memory/<name>/`), `project` (`.claude/agent-memory/<name>/`) or `local` (`.claude/agent-memory-local/<name>/`). Setting it gives the helper Read, Write and Edit for that folder. A reviewer that remembers "this team never uses default exports" improves over time, with the usual caveat from the memory lesson: notes can go stale, so review them.

**Try it.** Write `resolve_model` and `effective_tools`. Then design a `test-runner` helper: which three tools, which model, and which `maxTurns`?

## 3
### Invoking, isolation and when not to delegate

You have defined a subagent. How does work reach it? There are three ways, plus automatic delegation. The third diagram node is the summary coming back.

#### Ways to invoke

- **In words**: "Use the test-runner subagent to fix the failing tests." Claude calls it.
- **@-mention**: type `@agent-code-reviewer look at the auth changes`; Claude Code guarantees that agent is used for the task.
- **As the whole session**: `claude --agent code-reviewer`, or `"agent": "code-reviewer"` in `.claude/settings.json` (the flag wins). The session then runs with that agent's prompt, tools and model; `initialPrompt` can supply a first turn.
- **Automatically**: Claude reads each agent's `description` and delegates when a task matches. Phrases such as "use proactively" in a description encourage this. Combined descriptions above 15,000 tokens trigger a warning, since descriptions cost context just as skill descriptions do.

By default, a subagent that Claude spawns from your main conversation (other than the web fetcher) starts **in the background**: Claude continues while it works, and its permission prompts surface in the main session. Background helpers run with a smaller built-in tool set. `background: true` in the definition keeps it in the background even when asked to wait.

#### What isolation buys, and costs

The isolation is a deliberate design with consequences:

- **Gain: clean main context.** Reading 40 files costs the helper's window, not yours. Only its summary returns.
- **Gain: parallelism.** Independent questions can run side by side.
- **Cost: no shared history.** The helper does not know what you decided ten minutes ago. Whatever it needs must be in the **task text** Claude writes. A delegation that says "fix it" fails; "fix the failing test in `tests/test_billing.py`; the cause is the rounding change in `billing/tax.py`" works.
- **Cost: lossy return.** Only the final message comes back, so specifics the helper found but did not report are gone. Good subagent prompts say exactly what to report: file paths, line numbers, a yes/no and the evidence.
- **Cost: tokens.** Each helper pays for its own context; many small helpers can cost more than one session.
- **Cost: isolation of state.** A working directory change inside a helper does not carry to the main conversation.

A **fork** is the other flavour: it inherits the whole parent conversation, so it needs no briefing but also saves no context. Choose a fork when the task needs everything you have discussed, and a fresh subagent when it should work from a clean brief.

#### When to delegate

Good fits: broad searches ("where is X used?"), log or test-output digestion, independent reviews, tasks with a clear input and a small output, and anything where a narrower tool list is an advantage. Poor fits: tightly coupled edits that need your running context, small tasks where the briefing costs more than the work, and anything that needs a back-and-forth with you (helpers cannot ask you questions mid-run).

#### Subagent hooks

`SubagentStart` and `SubagentStop` events are configured in settings with a matcher on the agent's name, and a subagent can carry its own hooks in front matter that run only while it does (a `Stop` hook becomes `SubagentStop`). A neat use: a reviewer subagent with a `PreToolUse` hook on Bash that blocks anything but read-only commands.

#### Common mistakes

- **A vague description**, so Claude never delegates, or delegates everything.
- **A prompt that assumes shared history.**
- **Granting all tools** when two would do.
- **No instruction on what to return**, so the summary omits what you needed.
- **Forgetting the colon rule** and wondering why a file is skipped.
- **Misspelled field names**, ignored silently.
- **Expecting `permissionMode` or `hooks` to work in a plugin agent.**
- **Using subagents for everything**, paying overhead on small tasks.
- **Letting helpers run unbounded**, with no `maxTurns`.

**Try it.** After finishing the lab, write the front matter and a six-line prompt for a `migration-reviewer` helper that is read-only. What exactly must it report?

#### A worked scenario: a reviewer in the loop

Dev's team wants a second pair of eyes on every change, without cluttering the main chat. They add `.claude/agents/reviewer.md`:

```text
---
name: reviewer
description: Independent code review of the current diff. Use proactively before committing.
tools: Read, Grep, Glob, Bash(git diff *)
model: sonnet
maxTurns: 12
---
Review the staged diff. Report at most five findings, each as `file:line - problem - suggested fix`.
Ignore style the formatter handles. If nothing is wrong, say "no findings".
```

After finishing a feature, Claude (nudged by "use proactively") delegates: the reviewer reads the diff and the surrounding code in its own window, and returns four findings in the agreed shape. The main conversation grows by about fifteen lines instead of fifteen files. Dev fixes two findings, ignores one, and asks the reviewer again. The helper cannot edit files because it has no edit tool, and `maxTurns` keeps it from wandering. A month later the team compares results with and without the reviewer on twenty past pull requests, a small evaluation that tells them whether the added cost is worth it.

#### Questions people ask at this point

**Can a subagent use CLAUDE.md?** Custom subagents get their own prompt plus environment details; the built-in Explore and Plan agents start without CLAUDE.md. Use `omitClaudeMd` or skills to control what a helper receives.

**Can subagents talk to each other?** They report back to the parent, which coordinates. For persistent multi-agent teams there are separate, more advanced features.

**How do I make Claude use my subagent more?** Sharpen the description, add "use proactively", and mention it by name in CLAUDE.md for the cases that matter.

**What if the helper hits `maxTurns`?** It returns partial output; design prompts so that partial output is still useful (most important findings first).

**Is a subagent the same as a plugin agent?** A plugin can ship subagent files; they are the lowest-priority location and have fewer privileges.
