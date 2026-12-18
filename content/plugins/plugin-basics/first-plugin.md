## Standalone to plugin

| Standalone | Plugin |
|---|---|
| `.claude/skills/<n>/SKILL.md` | `skills/<n>/SKILL.md` |
| `.claude/commands/<n>.md` | `commands/<n>.md` |
| `.claude/agents/<n>.md` | `agents/<n>.md` |
| `hooks` in `settings.json` | `hooks/hooks.json` |
| `$CLAUDE_PROJECT_DIR/.claude/hooks/x.sh` | `${CLAUDE_PLUGIN_ROOT}/scripts/x.sh` |

Add `.claude-plugin/plugin.json` with at least a name. Skills now appear under the plugin's namespace.

## The hooks file

```text
{ "hooks": { "PreToolUse": [ { "matcher": "Bash", "hooks": [ { "type": "command", "command": "\"${CLAUDE_PLUGIN_ROOT}\"/scripts/guard.sh" } ] } ] } }
```

## Validating

`claude plugin validate ./my-plugin` prints what the plugin provides, then errors and warnings, and ends with `Validation passed`, `Validation passed with warnings` or `Validation failed`.
