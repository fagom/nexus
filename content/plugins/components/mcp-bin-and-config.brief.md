### What this is about
Plugins can ship MCP servers, executables and user options. You read `.mcp.json`, fill in the path variables, and resolve typed options with secrets masked.

### What you need to know
- Use `${CLAUDE_PLUGIN_ROOT}` for bundled paths; the plugin variables are not in Bash tool commands.
- `bin/` files are on the Bash path while the plugin is enabled.
- `userConfig` options are typed; sensitive ones go to the credential store.

### What you'll do
Run the cell to see sample configs. Then do the tasks.

## Task 1
Write `normalize_mcp(data)` for the wrapped and flat forms.

## Task 2
Write `substitute(text, root, project, config)`.

## Task 3
Write `resolve_options(schema, values)` returning `(resolved, errors, shown)`.
