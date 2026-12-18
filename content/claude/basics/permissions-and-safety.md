## Modes

`default` (shown as Manual in the CLI) prompts before most edits, shell commands and network requests. `acceptEdits` accepts file edits and common filesystem commands in the working directory. `plan` is for reading and exploring. `auto` lets a classifier check actions. `dontAsk` turns every would-be prompt into a refusal. `bypassPermissions` skips prompts. Start with `claude --permission-mode <mode>` or set `permissions.defaultMode` in settings.

## Rules

`permissions.allow`, `permissions.ask` and `permissions.deny` hold rules like `Bash(npm run *)`, `Bash(git commit *)`, `Read(./.env)`, `WebFetch(domain:example.com)` and `mcp__puppeteer__*`. A star can appear anywhere. `Bash(ls *)` matches `ls` and `ls -la`, while `Bash(ls*)` also matches `lsof`.

## Order

Rules are evaluated deny, then ask, then allow, and the first match decides. Use `/permissions` to see them and where each came from.
