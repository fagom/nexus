## Where skills live

`~/.claude/skills/<name>/SKILL.md` for you, `.claude/skills/<name>/SKILL.md` for a project, and `<plugin>/skills/<name>/SKILL.md` inside a plugin, where it is invoked as `/plugin-name:skill-name`. The older `.claude/commands/*.md` files still work.

## The file

Front matter, read only if `---` is the first line, then the instructions. All fields are optional and `description` is recommended: `name`, `description`, `when_to_use`, `argument-hint`, `arguments`, `disable-model-invocation`, `user-invocable`, `allowed-tools`, `model`, `effort`, `context`, `paths`, `hooks`. Keep SKILL.md under 500 lines and put detail in supporting files.

## Invoking

Claude sees each skill's description and loads the body when it fits the task. You start one by beginning your message with `/name`, for example `/deploy staging`. `$ARGUMENTS` carries what you typed after the name.
