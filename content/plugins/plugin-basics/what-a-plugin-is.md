## The unit

A plugin is a directory of skills, agents, hooks, MCP servers or other components that Claude Code installs and loads together. Its manifest is `.claude-plugin/plugin.json`. The manifest is optional: without it the name comes from the marketplace entry or the directory name.

## Layout

```text
my-plugin/
  .claude-plugin/plugin.json
  skills/review/SKILL.md
  agents/reviewer.md
  hooks/hooks.json
  .mcp.json
```

Only the manifest goes in `.claude-plugin/`. The skill above runs as `/my-plugin:review`.

## Manifest fields

`name` is required: kebab-case, no spaces, `@`, `:` or path separators. Common optional fields: `version`, `description`, `author` (an object with `name`), `license`, `homepage`, `repository`, `keywords`. Names beginning `claude-`, `anthropic-`, `anthropics-` or `cc-plugin-` are reserved.
