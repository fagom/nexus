## Adding servers

```text
claude mcp add --transport http notion https://mcp.notion.com/mcp
claude mcp add --env AIRTABLE_API_KEY=YOUR_KEY --transport stdio airtable -- npx -y airtable-mcp-server
claude mcp add-json <name> '<json>'
claude mcp list
claude mcp get <name>
claude mcp remove <name>
```

HTTP is recommended for remote servers, SSE is deprecated, and stdio runs a local process. The `--` separates Claude's options from the server command. Use `/mcp` inside a session to see status and authenticate.

## Scopes

`--scope local` (default, you in this project), `--scope project` (written to `.mcp.json` at the project root and shared), and `--scope user` (you, everywhere). A project server asks for approval before it is used.

## Names

`mcp__<server>__<tool>`, and for a server that comes from a plugin `mcp__plugin_<plugin>_<server>__<tool>`.
