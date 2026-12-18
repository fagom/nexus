### What this is about
Plugins are installed from a marketplace as `name@marketplace` and enabled at user, project or local scope. You parse references, resolve which plugins are on, and classify marketplace sources.

### What you need to know
- Local beats project, and project beats user; a layer overrides only what it mentions.
- A marketplace comes from `owner/repo`, a git URL, a local `./` path or a hosted `marketplace.json`.
- Test with `claude --plugin-dir` and `/reload-plugins` before publishing.

### What you'll do
Run the cell to see three settings layers. Then do the tasks.

## Task 1
Write `parse_plugin_ref(ref)` returning `(name, marketplace)`.

## Task 2
Write `enabled_plugins(user, project, local)` returning the sorted enabled ids.

## Task 3
Write `marketplace_source(s)` returning `(kind, ref)`.
