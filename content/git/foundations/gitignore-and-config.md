## Patterns

`*.log` ignores by name, `build/` ignores a folder, `!keep.log` makes an exception, and a leading `/` anchors to the repository root. The file itself is committed so everyone shares the rules.

## Scopes

`--system` applies to the machine, `--global` to your user, and `--local` to one repository. Set `user.name` and `user.email` once globally. Aliases save typing.

## Mistakes

A tracked file stays tracked when you ignore it. `git rm --cached <file>` untracks it and keeps the copy on disk.
