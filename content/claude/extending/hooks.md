## Configuration

```text
{ "hooks": { "PreToolUse": [ { "matcher": "Bash", "hooks": [ { "type": "command", "command": "${CLAUDE_PROJECT_DIR}/.claude/hooks/block-rm.sh" } ] } ] } }
```

Three levels: the event, a matcher group, and the handlers. Handler types are `command`, `http`, `mcp_tool`, `prompt` and `agent`. Put them in `~/.claude/settings.json`, `.claude/settings.json`, `.claude/settings.local.json`, managed settings, a plugin's `hooks/hooks.json`, or skill and subagent front matter.

## Input and output

The hook receives JSON on stdin (`session_id`, `cwd`, `permission_mode`, `hook_event_name`, and for tool events `tool_name` and `tool_input`). Exit 0 lets the action go ahead and any JSON printed is applied. Exit 2 blocks, with stderr as the reason. Any other code is a non-blocking error.

## Matchers

A matcher of `*`, empty or omitted matches everything. Letters, digits, `_`, `-`, spaces, `,` and `|` make an exact name or a list. Anything else is an unanchored JavaScript regular expression.
