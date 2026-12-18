### What this is about
Claude Code asks before it acts. You model how it decides: whether a rule matches a call, what the decision is when allow, ask and deny rules overlap, and what each permission mode does to a prompt.

### What you need to know
- A rule is `Tool` or `Tool(specifier)`; a star matches any characters.
- `Bash(ls *)` matches `ls` and `ls -la`, but not `lsof`; `Bash(ls*)` also matches `lsof`.
- `Tool(*)` and a bare `Tool` match every use; `mcp__server__*` matches all tools of a server.
- Rules are evaluated deny, then ask, then allow. The first match decides.
- Modes: `default` prompts, `acceptEdits` accepts edits in the working directory, `dontAsk` denies what would prompt, `bypassPermissions` skips prompts.

### What you'll do
Run the cell to see a small rule set. Then do the tasks: write the matcher, write the decision function that checks the lists in order, and write the mode table.

## Task 1
Write `rule_matches(rule, tool, arg)`. A rule without parentheses matches when the tool name matches (a star matches any characters). `Tool(*)` matches any argument. Otherwise the tool must be equal and the specifier must match the whole argument, where a star matches any characters; a specifier ending in a space and a star also matches the bare command.

## Task 2
Write `decide(rules, tool, arg, fallback="ask")`. Check the lists deny, ask and allow in that order with `rule_matches` and return the name of the first list with a matching rule, or `fallback`.

## Task 3
Write `mode_decision(mode, kind, in_workdir)`. Reads are always allowed. `default` asks for everything else. `acceptEdits` allows `edit` and `fs_command` inside the working directory and asks otherwise. `dontAsk` turns what `default` would ask into `deny`. `bypassPermissions` allows everything.
