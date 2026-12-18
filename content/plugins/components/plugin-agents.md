## An agent file

```text
---
name: reviewer
description: Independent code reviewer. Use proactively after changes.
tools: Read, Grep
---
You review code and report problems. You never edit files.
```

In a plugin named `deploy-tools` it is `deploy-tools:reviewer`.

## Ignored fields

`permissionMode`, `hooks`, `mcpServers` and `initialPrompt` are ignored when an agent ships in a plugin. If an agent depends on them, keep it in the project, or provide the hook or server from the plugin's own `hooks/` and `.mcp.json`.

## Tools

A `tools` list limits what the agent can call. Leave it out and the agent inherits what the session has.
