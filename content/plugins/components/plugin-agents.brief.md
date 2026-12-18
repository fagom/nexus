### What this is about
A plugin agent is a Markdown file with a description, an optional tool list and a prompt. You parse front matter, lint an agent for the fields plugins ignore, and work out its effective tools.

### What you need to know
- `permissionMode`, `hooks`, `mcpServers` and `initialPrompt` are ignored for plugin agents.
- The description decides when the main session delegates.
- A `tools` list restricts the agent; no list means it inherits everything.

### What you'll do
Run the cell to see a sample agent. Then do the tasks.

## Task 1
Write `parse_frontmatter(text)` returning `(meta, body)`.

## Task 2
Write `lint_agent(text, plugin)` returning the id, ignored fields and warnings.

## Task 3
Write `effective_tools(meta, available)` returning `(allowed, unknown)`.
