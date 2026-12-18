## Handler shape

```text
{ "hooks": { "PreToolUse": [ { "matcher": "Bash", "hooks": [ { "type": "command", "command": "\"${CLAUDE_PLUGIN_ROOT}\"/scripts/guard.sh" } ] } ] } }
```

## The contract

The script receives the event as JSON on standard input, for example `{"tool_name": "Bash", "tool_input": {"command": "..."}}`. Exit 0 to allow. Exit 2 to block, with a message on standard error that Claude sees.

## Where things live

`${CLAUDE_PLUGIN_ROOT}` is the installed plugin and changes on update. `${CLAUDE_PLUGIN_DATA}` is a persistent directory for state. Hooks in `plugin.json` merge with `hooks/hooks.json`.
