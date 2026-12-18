## 1
### Events: moments you can hook

Everything so far has been persuasion. CLAUDE.md asks the model to behave; a skill hands it a procedure; even a permission rule is a policy the harness checks only for the tools it covers. Sometimes you need something stronger and more general: **"every time Claude is about to run a shell command, run my script first, and if my script says no, do not run it."** That is a **hook**.

A hook is a command (or an HTTP call, or a prompt to a model) that Claude Code runs at a defined point in its lifecycle. Because the harness runs it, not the model, it is **deterministic**: it cannot be forgotten, argued with or skipped. That makes hooks the right tool for rules that must hold every time, such as "never edit anything under `migrations/applied/`", "run the formatter after every file edit", "log every command", or "stop Claude from finishing while the tests are red". The first diagram node is the tool call that is about to happen; the second is the hook that sees it first.

#### The events

The documentation lists a long set of events. The ones you will use constantly:

| Event | When it fires | Can it block? |
|---|---|---|
| `SessionStart` | a session begins or resumes (matcher: `startup`, `resume`, `clear`, `compact`, `fork`) | no, but can add context |
| `UserPromptSubmit` | you submit a prompt, before Claude processes it | yes |
| `PreToolUse` | before a tool call runs | yes |
| `PermissionRequest` | when a permission dialog would be shown | can decide it |
| `PostToolUse` | after a tool call succeeded | the tool already ran, so it feeds back |
| `Stop` | Claude finishes responding | yes, can ask it to continue |
| `SubagentStart`, `SubagentStop` | a subagent begins or ends | stop can block |
| `PreCompact`, `PostCompact` | around context compaction | |
| `Notification` | Claude Code sends a notification | no |
| `SessionEnd` | the session ends | no |

There are more (about thirty-five in the version this lesson was checked against), including `PostToolUseFailure`, `PermissionDenied`, `InstructionsLoaded`, `ConfigChange`, `CwdChanged`, `FileChanged`, `WorktreeCreate` and model-switch events. Start with the four that cover most needs: `PreToolUse` to guard, `PostToolUse` to react, `UserPromptSubmit` to check or enrich a prompt, and `Stop` to enforce a finishing condition.

#### Configuration: three levels

```text
{ "hooks": { "PreToolUse": [ { "matcher": "Bash", "hooks": [
    { "type": "command", "command": "${CLAUDE_PROJECT_DIR}/.claude/hooks/block-rm.sh" } ] } ] } }
```

Read it from the outside in: the **event** (`PreToolUse`), a **matcher group** (which tools), and the **handlers** to run for that match. Where does this JSON go? The same settings files you met earlier: `~/.claude/settings.json` (you, everywhere), `.claude/settings.json` (shared with the team), `.claude/settings.local.json` (you, here, not committed), managed settings, a plugin's `hooks/hooks.json`, and the front matter of a skill or subagent. A hook in a skill or subagent exists only while that skill or subagent is active.

A handler's `type` is one of `command` (run a program), `http` (POST the event to a URL), `mcp_tool` (call an MCP tool), `prompt` (ask a model a yes/no question) and `agent` (run a verifying agent). Common fields are `timeout` in seconds (the default for a command is 600), `if` (a permission-rule filter such as `"Bash(git *)"` so the hook runs only for matching calls) and `statusMessage`. For commands, `args` selects **exec form** with no shell; the documentation's advice is to prefer exec form for any hook that references a path placeholder, because it avoids quoting accidents.

#### Matchers

The matcher decides which tool calls trigger the group. The rules from the documentation: `"*"`, an empty string or no matcher matches everything; a matcher made **only** of letters, digits, `_`, `-`, spaces, commas and `|` is an **exact name or list** (`Edit|Write`); anything else is an **unanchored JavaScript regular expression** (`mcp__github__.*`, `^Notebook`). Note the catch: because plain names are exact, `Bash` does **not** match `BashOutput`, and because regexes are unanchored, `Notebook` as a regex would match `MyNotebookTool`. A matcher on an event that has no matcher support is silently ignored. The third lab task, `matcher_matches`, implements exactly these rules; its check pins the exact-versus-regex difference.

**Try it.** In the lab, print the event JSON and read its fields: `hook_event_name`, `tool_name`, `tool_input`. Those are what your script sees.

## 2
### Decisions: exit codes and JSON

When the hook runs, Claude Code sends it **JSON on stdin** describing the event. Common fields: `session_id`, `transcript_path`, `cwd`, `permission_mode`, `hook_event_name`. For tool events, add `tool_name` and `tool_input` (for Bash, `tool_input.command`; for Edit, Write and Read, `tool_input.file_path` as an absolute path). `PostToolUse` also carries `tool_response`. A `UserPromptSubmit` hook receives the `prompt`. The script reads this, decides, and answers in one of two ways. The second diagram node is the decision.

#### Way one: the exit code

This is the simplest protocol, and the rules are strict:

- **Exit 0**: success. The action goes ahead. Any JSON the hook printed is applied. Importantly, **Claude never sees stderr from a hook that exits 0**.
- **Exit 2**: a **blocking error**. On events that can block, the action is stopped and **stderr is fed back as the reason**, so the model learns why and can adjust.
- **Any other code** (1, 127, a crash): a **non-blocking error**. The action proceeds and the failure is noted. This is the trap: **a hook that exits 1 does not block anything.** The documentation says it plainly: to enforce a policy, use exit 2.

Two refinements. `"onFailure": "block"` on a handler makes failures (a crash, a non-zero code other than 2, a timeout, invalid output) block rather than proceed, which is the safer setting for a security hook because a broken guard then fails closed instead of open. And a **timed-out** PreToolUse command hook does not block unless `onFailure` is `block`. The first lab task, `hook_outcome`, is this table as a function; run the check and watch it separate "script crashed" from "script said no".

#### Way two: JSON on stdout

Exit 0 with a JSON object can express richer decisions. For `PreToolUse` the output is nested in `hookSpecificOutput`:

```text
{ "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "migrations/applied is read-only" } }
```

`permissionDecision` is one of `allow`, `deny`, `ask` (force a prompt) or `defer` (only with non-interactive `-p` mode). The reason is shown to Claude for a deny, so the model can respond sensibly. A hook can also return `updatedInput`, which **replaces the tool's input** (for example to add a safe flag to a command), and `additionalContext`, text added to the conversation. Other events use a simpler shape: top-level `decision: "block"` with a `reason` for `UserPromptSubmit`, `PostToolUse` and `Stop`, and common fields such as `continue`, `stopReason` and `systemMessage`.

Some fine print the lab encodes, because it bites in practice:

- **Stdout counts as JSON only if it is a single JSON object and nothing else** (whitespace aside). A debugging `echo` before the JSON turns the whole output into plain text and the decision is ignored. The check includes this case.
- **Exit 2 wins over JSON `allow`.** A PreToolUse call stays blocked even if the JSON says allow. If the JSON also carries a reason, that reason is used instead of stderr.
- Multiple outputs: if you print JSON, print only the JSON.

#### A tiny example script

```text
#!/bin/bash
# Block edits to applied migrations. Reads the event JSON on stdin.
path=$(jq -r '.tool_input.file_path // empty')
case "$path" in
  */migrations/applied/*) echo "applied migrations are immutable" >&2; exit 2 ;;
esac
exit 0
```

It is nine lines, deterministic, and does something no instruction file can guarantee. Test hooks like any script: feed them sample JSON and assert on the exit code and output, which is exactly what the lab does and what the evals module will formalise.

#### PostToolUse and Stop hooks

A `PostToolUse` hook cannot undo the tool call, since it already ran, but it can **react**: run the formatter on the edited file, run a linter and feed errors back (exit 2 shows stderr to Claude), or log the call. A `Stop` hook is the quality gate: when Claude is about to finish, the hook can run the tests and, if they fail, block with a reason, which makes Claude continue. Beware loops: a Stop hook that always blocks traps the session. The hook input carries a flag saying a stop hook is already active so a script can detect that and let go; check the reference for the exact field in your version.

**Try it.** In the lab, write `hook_outcome` and then change one test input so the hook crashes with exit 1. Does the action proceed? That is the single most important property to understand about hooks.

## 3
### Several hooks, and running them safely

One tool call can match several hooks, from different files: your user settings, the project, a plugin. They all run, and Claude Code must combine their answers. The rule from the documentation is a strictness order for PreToolUse decisions: **deny beats defer, which beats ask, which beats allow**. So any single hook can veto, and a hook cannot make something *more* permitted than a stricter hook decided. The third diagram node is the combination. The second lab task, `combine`, is just that loop over the four words, and it is worth noticing that it is the same shape as the permissions lesson: the safe answer wins.

This is also how hooks and permission rules interact. A hook that returns `allow` does not bypass your deny rules: deny rules still apply. A hook that returns `deny` blocks even in the most permissive mode. So hooks can **tighten** policy at any level, and the way to loosen it is through settings, which are themselves governed by managed policy.

#### Environment and paths

Hooks run as your user with your environment (minus some credentials: the OpenTelemetry variables and the Claude OAuth token are removed from a hook's inherited environment). Useful variables from the documentation: `CLAUDE_PROJECT_DIR` is the directory the session started in; in a plugin, `CLAUDE_PLUGIN_ROOT` is the install directory and `CLAUDE_PLUGIN_DATA` a persistent data directory; and `SessionStart` hooks can persist environment variables for the session by writing `export` lines to the file named by `CLAUDE_ENV_FILE`. Always reference scripts through these variables, not relative paths, since the working directory changes.

#### Practical patterns

- **Guardrail**: a PreToolUse hook with matcher `Bash` and an `if` of `Bash(rm *)` that blocks recursive deletes or checks the path.
- **Protect files**: matcher `Edit|Write`, deny paths such as `.env`, lockfiles and generated code. (A permission deny rule can do some of this too; use a hook when the logic needs code.)
- **Auto-format**: PostToolUse on `Edit|Write` runs the formatter on `tool_input.file_path`.
- **Context injection**: SessionStart prints the current branch and open issues; `UserPromptSubmit` adds relevant notes.
- **Quality gate**: `Stop` runs the test suite; failure blocks with the failing output as the reason.
- **Audit log**: a PostToolUse hook appends every command to a file or sends it to a log service, for compliance.
- **Notifications**: the `Notification` event pings you when Claude waits for input.

#### What can go wrong

- **Exit 1 instead of 2**, so the "guard" never blocks.
- **Debug output on stdout** that corrupts a JSON decision.
- **Slow hooks**: a hook adds latency to every matching call, so a five-second check on every `Read` makes the session crawl. Narrow the matcher and use `if`.
- **Quoting and path bugs** in shell-form commands; use exec form with `args`.
- **A hook that depends on a tool missing on a teammate's machine** (`jq`), failing open. Prefer `onFailure: "block"` for security hooks and document the dependency.
- **Infinite Stop loops.**
- **Trusting input**: the hook reads `tool_input` that may be influenced by an attacker (prompt injection); treat it as untrusted data, never `eval` it.
- **Committing a hook nobody reviewed**: hooks run arbitrary commands, so project hooks deserve the same review as CI scripts.

**Try it.** Write `combine`, then think of a rule set where one hook says allow and another says ask. Which wins, and does that match what you would want from a security point of view?

#### A worked scenario: protecting a database folder

A team's repository has `db/applied/`, migrations that have already run in production and must never change. An engineer asks Claude to "tidy the migrations", and Claude starts editing an applied file. The team's `.claude/settings.json` contains a `PreToolUse` hook with matcher `Edit|Write` that runs a short script. The script reads `tool_input.file_path`, sees `db/applied/0042_add_index.sql`, writes "applied migrations are immutable; add a new migration instead" to stderr and exits 2. Claude Code refuses the edit and returns that sentence to the model, which then proposes a new migration file. No instruction in CLAUDE.md was needed to make this reliable, and nothing a prompt says can switch the hook off, because it runs in the harness. The same repository also has a `PostToolUse` hook running the formatter and a `Stop` hook running `make check` before Claude may declare the task done. All three scripts are under forty lines and reviewed like code.

#### Questions people ask at this point

**Can a hook stop Claude from reading a secret file?** A PreToolUse hook on `Read` can deny the call. Permission deny rules do the same without code; use the rule when it is enough, the hook when you need logic.

**Do hooks work in headless mode?** The reference documents a `defer` decision that applies only in non-interactive `-p` mode, so hooks are part of that mode; check the reference for your version before relying on a specific event in CI.

**What is the difference between a `prompt` hook and a `command` hook?** A command hook runs your program deterministically; a prompt hook asks a model to judge, which is flexible but probabilistic and adds cost.

**Can a hook change what Claude sees?** `additionalContext`, `updatedInput` and, for PostToolUse, `updatedToolOutput` can reshape what flows back, which is powerful and should be used sparingly and transparently.

**How do I debug a hook?** Run it by hand with a sample JSON file, check the exit code, and keep stdout clean. Check the settings files listed above to see what is configured.
