### What this is about
MCP servers add outside tools to Claude Code. You model the three mechanical pieces: expanding environment variables in `.mcp.json` so secrets stay out, validating server entries, and building the tool names that rules and hooks must use.

### What you need to know
- `${NAME}` expands from the environment and `${NAME:-default}` uses the default when the variable is unset; an unset variable with no default stays exactly as written.
- An entry with no `type` and a `command` is stdio; an entry with a `url` and no `type` is not read as a remote server.
- `streamable-http` is an alias for `http`; `stdio` needs `command`; `http`, `sse` and `ws` need `url`.
- A tool is named `mcp__<server>__<tool>`; for a plugin server it is `mcp__plugin_<plugin>_<server>__<tool>`, with characters outside `A-Za-z0-9_-` replaced by `_`.

### What you'll do
Run the cell to see a project config. Then do the tasks: expand variables, validate the entries, and name the tools.

## Task 1
Write `expand_env(text, env)` with the substitution rules above.

## Task 2
Write `parse_mcp_config(cfg)` returning `(servers, errors)`; each error starts with the server name and a colon.

## Task 3
Write `mcp_tool_name(server, tool, plugin=None)` building both name forms.
