## Where it lives

`~/.claude/CLAUDE.md` for you everywhere, `./CLAUDE.md` or `./.claude/CLAUDE.md` for the project (commit it), `./CLAUDE.local.md` for your private notes in this project (add it to `.gitignore`), and a managed policy file for organisations. Subdirectory files load once Claude works with a file there. All files found are concatenated, from the highest directory to the working directory, and `CLAUDE.local.md` follows `CLAUDE.md`.

## Imports and rules

`@path/to/file` imports a file, resolved relative to the importing file, to a maximum of four hops, and not inside code spans or fenced blocks. Files in `.claude/rules/` load at launch, unless their front matter lists `paths:` globs, in which case they apply to matching files.

## Auto memory

Claude can keep its own notes, in `~/.claude/projects/<project>/memory/`, with the first 200 lines or 25 KB of `MEMORY.md` loaded at the start. Toggle it with `/memory`. Use `/init` to generate a first CLAUDE.md.
