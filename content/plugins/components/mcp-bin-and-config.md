## .mcp.json

```text
{ "mcpServers": { "files": { "command": "${CLAUDE_PLUGIN_ROOT}/bin/server", "args": ["--root", "${CLAUDE_PROJECT_DIR}"] } } }
```

I validated both this wrapped form and a flat map of server names; both are accepted.

## bin/

Executables in `bin/` are on the Bash tool's `PATH` while the plugin is enabled. The validator notes that claude.ai refuses plugins with files in `bin/`, so keep that in mind if you publish there.

## userConfig

```text
"userConfig": { "api_token": { "type": "string", "title": "Token", "description": "API token", "sensitive": true, "required": true } }
```

Keys use letters, digits and underscores and cannot start with a digit. Types are `string`, `number`, `boolean`, `directory` and `file`. Reference a value as `${user_config.api_token}`.
