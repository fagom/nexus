## Files

User `~/.claude/settings.json`, shared project `.claude/settings.json`, project local `.claude/settings.local.json`, the command line `--settings <file-or-json>`, and managed settings in a system directory. Files are strict JSON: a comment or a trailing comma is a syntax error.

## Precedence

Highest first: managed settings, command line, project local, shared project, user. A scalar such as `model` takes the highest layer that sets it. List keys such as `permissions.allow` combine across layers. `fallbackModel` and `modelPicker` take the whole value from one source.

## Model choice

`--model` beats the `ANTHROPIC_MODEL` environment variable, which beats `model` from any settings file.

## Trust

`permissions.allow`, additional directories and most `env` values apply only after a folder is trusted; `deny` and `ask` apply immediately. `auto` and `bypassPermissions` as a default mode do not take effect from project or local files.
