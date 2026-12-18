### What this is about
Claude starts every session knowing only what is loaded for it. You model how memory files are found and ordered, how `@` imports are expanded with their limits, and which path-scoped rules apply to the files being touched.

### What you need to know
- Files are concatenated, not overridden: user file first, then each directory from the root down to the working directory, with `CLAUDE.local.md` after `CLAUDE.md`.
- `@relative/path` on its own line imports a file, resolved from the importing file, to a maximum of four hops, and never inside code fences.
- Lines that are only an HTML comment are stripped.
- A rule in `.claude/rules` with `paths` globs applies to matching files; a rule without `paths` always loads.
- In a glob, `**` crosses `/` and `*` does not.

### What you'll do
Run the cell to see a small set of memory files. Then do the tasks: list the files that load in order, expand imports, and decide which rules apply.

## Task 1
Write `load_order(files, cwd, home)`. Return the paths that load, in order: the user file `<home>/.claude/CLAUDE.md`, then for each directory from `/` down to `cwd`, `CLAUDE.md`, `.claude/CLAUDE.md` and `CLAUDE.local.md`, for each that exists.

## Task 2
Write `expand_imports(path, files, depth=4)`. Replace each line that is exactly `@relative/path` with the imported file's expanded text, if it exists, to at most `depth` hops. Lines inside fenced blocks are never imports. Remove lines that are only an HTML comment.

## Task 3
Write `rules_for(rules, touched)`. A rule mapped to `None` always applies; otherwise it applies when at least one glob matches at least one touched file. Return the sorted names.
