### What this is about
A subagent is a Markdown file that defines a helper with its own prompt, tools and model, running in a separate context window. You model how Claude Code reads the file, which model the helper gets, and which tools survive the allow and deny lists.

### What you need to know
- A file is skipped when the opening `---` is not on line one, `name` or `description` is missing, or `name` starts with `-`, contains `:` or exceeds 256 characters.
- `tools` absent means the helper inherits the available tools; a list narrows them.
- Model order: the call's model, then the definition (`inherit` means the main model), then the environment variable, then the main model.
- `disallowedTools` is applied first, then `tools` is resolved against what remains; `*` matches any characters.

### What you'll do
Run the cell to see a definition. Then do the tasks: parse it, resolve the model, and narrow the tools.

## Task 1
Write `parse_agent(text)`. Return `None` for a file that would be skipped, otherwise `name`, `description`, `tools` (list or `None`), `model` (or `None`) and `prompt`.

## Task 2
Write `resolve_model(call_model, agent_model, env_model, main_model)` following the order above.

## Task 3
Write `effective_tools(inherited, tools, disallowed)`: remove what `disallowed` matches, then keep only what `tools` matches (unless it is `None`), in the original order.
