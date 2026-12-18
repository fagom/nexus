### What this is about
A plugin bundles skills, agents, hooks and servers under one name. You will validate a manifest the way the real validator does, take inventory of a plugin's files, and build the names users type.

### What you need to know
- Only `name` is required: kebab-case, not reserved, with explicit `./` paths.
- Components sit at the plugin root; only the manifest goes in `.claude-plugin/`.
- A skill `review` in plugin `deploy-tools` runs as `/deploy-tools:review`.

### What you'll do
Run the cell to see a manifest and a file list. Then do the tasks.

## Task 1
Write `parse_manifest(text)` returning `(manifest, errors, warnings)`.

## Task 2
Write `inventory(paths)` to list a plugin's components and warn about misplaced files.

## Task 3
Write `qualified_names(name, inv)` to produce the names users type.
