---
title: Hooks
level: intermediate
minutes: 14
summary: Run your own command at fixed moments in a session, so that a rule holds every time and not just most of the time.
outcomes:
  - Choose the right event for a rule
  - Block an action and tell Claude why
  - Avoid hooks that slow down or trap a session
key_points:
  - A hook is a command the harness runs at a fixed moment. The model has no say in it.
  - PreToolUse can stop an action. PostToolUse can only react to it.
  - Exit code 0 means carry on, and 2 means block. What you print to standard error tells Claude why.
  - Keep hooks fast and quiet, because they run many times in every session.
references:
  - {kind: docs, title: Get started with hooks, url: "https://code.claude.com/docs/en/hooks-guide", source: Claude Code docs, minutes: 25, why: "Ready-made hooks for formatting, notifications and protected files."}
  - {kind: docs, title: Hooks reference, url: "https://code.claude.com/docs/en/hooks", source: Claude Code docs, why: "Every event, with the exact input it receives and the output it accepts."}
  - {kind: docs, title: "Best practices: enforce the check with a Stop hook", url: "https://code.claude.com/docs/en/best-practices", source: Claude Code docs, why: "A complete Stop hook example with the reasoning behind it."}
interview:
  - q: Why use a PreToolUse hook when a deny rule could block the command?
    level: intermediate
    a: A deny rule matches a pattern. A hook can decide with code. It can check the current branch, look at the contents of an edit, or ask another system. Use the rule when a pattern is enough, because it is simpler and can't crash. Use the hook when the answer depends on something.
  - q: A Stop hook runs the full test suite, and developers complain. What do you change?
    level: advanced
    a: Run it only when it matters. Skip it if no source files changed, run only the tests related to the changed files, and leave the full suite to CI. Make sure an existing failure can't trap the session by comparing with the state before the work. Print only the failures, since the output goes into the context.
---
You wrote "always run the formatter after editing" in `CLAUDE.md`. It works, mostly. Then comes a long session, a compacted conversation, and one unformatted file in the pull request. A hook closes that gap. It is your command, run by the harness, at a moment you choose.

## Moments you can hook into

Claude Code announces what it is doing through **events**. There are more than thirty. These six cover most needs:

| Event | When it fires | Typical use |
|---|---|---|
| `SessionStart` | A session begins, resumes or was compacted | Load the current ticket or branch status |
| `UserPromptSubmit` | You press Enter | Add context, or stop a prompt that contains a secret |
| `PreToolUse` | Before a tool runs | **Block** something dangerous |
| `PostToolUse` | After a tool succeeded | Format the edited file |
| `Stop` | Claude wants to finish | Refuse until the checks pass |
| `Notification` | Claude needs you | Show a desktop alert |

:::slides
title: One edit, with hooks around it
nodes:
  llm: llm 0,1.4 Claude
  pre: guardrail 3,1.4 PreToolUse | can block
  tool: tool 6,1.4 Edit tool
  post: gateway 9,1.4 PostToolUse | can react
  stop: lock 4.5,3.6 Stop | can refuse
frames:
  - title: Claude asks to edit a file
    text: Before the tool runs, the harness starts your `PreToolUse` hook and hands it the details as JSON.
    links: ["llm ~> pre: edit .env"]
  - title: The hook says no
    text: It exits with code 2 and prints a reason. The edit never happens, and Claude reads the reason and tries another way.
    links: ["pre ~> llm: exit 2, use .env.example"]
  - title: An allowed edit goes through
    text: Exit code 0 means "no objection". The normal permission rules still apply after that.
    links: ["llm -> pre: edit app.ts", "pre ~> tool: exit 0"]
  - title: Then PostToolUse runs
    text: The file has changed. Your formatter tidies it up, every time, whether Claude remembers or not.
    links: ["tool ~> post: done"]
  - title: Finally, Stop
    text: When Claude wants to finish, this hook can run your checks and send it back to work.
    links: ["llm ~> stop: I'm done", "stop ~> llm: exit 2, 1 type error"]
:::

## Two hooks worth having

Hooks live in a settings file. This one formats each file that Claude edits:

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "f=$(jq -r '.tool_input.file_path') && npx prettier --write --ignore-unknown \"$f\""
          }
        ]
      }
    ]
  }
}
```

Read it from the outside in. The **event** is `PostToolUse`. The **matcher** limits it to the two tools that change files. The **command** receives JSON on standard input, takes out the file path, and formats it.

The second hook protects files. Save a script, make it executable, and register it under `PreToolUse` with the same matcher:

```bash
#!/bin/bash
path=$(jq -r '.tool_input.file_path // empty') || exit 2

case "$path" in
  *.env|*/migrations/applied/*)
    echo "$path is protected. Add a new migration instead." >&2
    exit 2 ;;
esac
exit 0
```

Look at the message. It tells Claude what to do **instead**. A bare "blocked" makes it guess, and the guess is often the same edit by another route.

:::quiz
questions:
  - q: "You want to stop Claude from ever editing files in `generated/`. Which event?"
    options: ["PostToolUse", "PreToolUse", "Stop", "Notification"]
    answer: 2
    why: Only an event that fires before the tool can prevent it. PostToolUse is too late, since the file has already changed.
  - q: "A hook script has a bug and exits with code 1. What happens on a PreToolUse event?"
    options: ["The action is blocked", "The session ends", "The action goes ahead, since only code 2 blocks", "Claude fixes the script"]
    answer: 3
    why: Most failures don't block, so a broken guard lets everything through. That's why the script above ends with `|| exit 2` if it can't read its input.
  - q: "Where does Claude read the reason for a block?"
    options: ["In what the script prints to standard error", "In the exit code", "In CLAUDE.md", "In the git log"]
    answer: 1
    why: With exit code 2, standard error is passed to Claude. Write it as an instruction.
:::

## Refuse to stop

The `Stop` event is the strongest of all, because it decides whether work is finished. A small script makes "the type check must pass" a fact:

```bash
#!/bin/bash
if ! out=$(npm run --silent typecheck 2>&1); then
  echo "Type check failed. Fix these before finishing:" >&2
  echo "$out" | tail -20 >&2
  exit 2
fi
```

It prints only the last 20 lines, because everything it prints lands in the context. And there is a safety valve: after eight blocks in a row Claude Code may end the turn anyway, so a check that can't pass doesn't loop forever.

:::compare
title: Not only shell commands
tabs:
  - label: command
    text: "Runs a script on your machine. Fast, exact and free. Start here."
  - label: prompt
    text: "Asks a small, quick model a yes or no question. Good for rules a script can't express, such as “does this commit message explain why?”"
  - label: agent
    text: "Starts an agent that can read files before it decides. More thorough, slower, and still experimental."
  - label: http and mcp_tool
    text: "Sends the event to a web address, or calls a tool on a connected MCP server. Useful for central logging or a company-wide policy."
:::

## Good manners for hooks

A hook runs dozens of times in a session. Small flaws add up.

- **Be fast.** A two-second hook on each edit costs minutes per session. Save slow checks for `Stop` or CI.
- **Be quiet.** Print nothing on success.
- **Be narrow.** Use a matcher, so that it runs only for the tools it concerns.
- **Be clear.** Every block should say what to do next.

:::note
kind: warning
title: Hooks run with your access
text: |
  A hook is a program that starts by itself on your computer, outside the sandbox. Read the hooks in a project before you trust it, especially those in `.claude/settings.json` of a repository you just cloned. `/hooks` lists everything that is active.
:::

:::sort
prompt: Hook, deny rule, or instruction?
buckets: [Hook, Deny rule, Instruction]
items:
  - {text: "Format each file after an edit", into: Hook, why: "An action at a fixed moment."}
  - {text: "Never run `terraform destroy`", into: Deny rule, why: "A fixed pattern. A rule is simpler than a script."}
  - {text: "Prefer early returns to nested ifs", into: Instruction, why: "It needs judgement."}
  - {text: "Block commits on Friday after 4 pm", into: Hook, why: "The answer depends on something only code can check."}
:::

:::think
prompt: |
  A teammate suggests a `Stop` hook that runs the full test suite, which takes six minutes. What problems do you expect?
answer: |
  Every small question now ends with a six-minute wait, even if no code changed. If one test was already failing, Claude is sent back to fix something unrelated. And a long test log fills the context each time. Better: skip the hook when no source files changed, run only the related tests, print only failures, and let CI run the full suite before the merge.
:::
