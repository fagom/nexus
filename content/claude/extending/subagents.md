## The file

`.claude/agents/code-reviewer.md` (project), `~/.claude/agents/` (you), or a plugin's `agents/` folder.

```text
---
name: code-reviewer
description: Reviews diffs for bugs and style. Use proactively after code changes.
tools: Read, Grep, Glob
model: sonnet
---
You review code. Report only real problems, with file and line.
```

Only `name` and `description` are required. Other fields include `disallowedTools`, `permissionMode`, `maxTurns`, `skills`, `mcpServers`, `hooks`, `memory`, `background`, `effort`, `isolation` and `color`. A file with no name, no description, an opening `---` that is not on line one, or a name that starts with `-`, contains `:` or is over 256 characters is skipped.

## Using one

Ask in words ("use the code-reviewer subagent"), mention it with `@agent-code-reviewer`, or run the whole session as one with `claude --agent code-reviewer`. Claude also delegates by itself when a task matches a description.
