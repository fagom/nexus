### What this is about
A skill is a folder with a `SKILL.md`: front matter plus instructions. You model how Claude Code reads one, what stays in context for routing, and how the arguments you type flow into the body.

### What you need to know
- Front matter is read only when `---` is the first line of the file.
- The name defaults to the folder name; the description defaults to the first non-empty body line.
- `disable-model-invocation: true` stops Claude starting the skill itself; `user-invocable: false` hides it from the `/` menu.
- `allowed-tools` is separated by spaces or commas, but a space inside parentheses belongs to the tool.
- `$ARGUMENTS` is everything typed after the name, `$name` is a word by position, and unused arguments are appended as an `ARGUMENTS:` line.

### What you'll do
Run the cell to see a skill file. Then do the tasks: parse the file into a record, work out what is listed in context, and substitute arguments into the body.

## Task 1
Write `parse_skill(text, dirname)`. Return `name`, `description`, `when_to_use`, `model_invocable`, `user_invocable`, `allowed_tools` and `body`, with the defaults and the tool-splitting rule above.

## Task 2
Write `skill_listing(skills, limit=1536)`. Return a dict from name to the text that stays in context (description, a space, `when_to_use`, stripped and cut to the limit), leaving out skills Claude may not invoke.

## Task 3
Write `substitute_args(body, args, names=())`. Replace `$ARGUMENTS` and `$<name>` placeholders, leave other `$` words alone, and append `ARGUMENTS:` when no placeholder was used.
