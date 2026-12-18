### What this is about
Skills load by description, commands are flat prompts, and manifest paths either add to or replace the default folders. You lint skills, validate manifest commands and work out which folders are scanned.

### What you need to know
- A description should say what the skill does and when to use it, briefly.
- A manifest command has exactly one of `source` or `content`.
- Paths add for skills, hooks and servers, and replace for commands, agents and output styles.

### What you'll do
Run the cell to see sample skills and a manifest. Then do the tasks.

## Task 1
Write `parse_frontmatter` and `lint_skill(text, folder)`.

## Task 2
Write `commands_from_manifest(manifest, files)` returning `(names, errors)`.

## Task 3
Write `scan_dirs(manifest, present)` returning the folders scanned per type.
