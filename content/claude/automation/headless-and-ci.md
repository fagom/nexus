## Print mode

`claude -p "prompt"` (or `--print`) runs one prompt non-interactively and exits with code 0 on success. Input can be piped: `cat build-error.txt | claude -p "explain the root cause" > out.txt` (stdin is capped at 10 MB). `--output-format` is `text` (default), `json` or `stream-json`.

## Permissions without a person

`--allowedTools` uses permission-rule syntax, for example `"Bash(git commit *)"`. `--permission-mode` takes values such as `acceptEdits` or `dontAsk`; `--permission-prompts none` denies anything that would prompt unless a hook allows it. `--max-budget-usd` stops a run at a spending cap. `--bare` skips auto-discovery of hooks, skills, subagents, MCP servers, auto memory and CLAUDE.md for a faster, more reproducible start.

## The JSON result

`result`, `session_id`, `is_error`, `subtype`, `total_cost_usd`, and with `--json-schema` a `structured_output`.
