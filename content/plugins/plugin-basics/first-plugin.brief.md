### What this is about
You turn a project's `.claude` setup into a plugin: map the files, rewrite the hooks into the `hooks.json` form, and check the result.

### What you need to know
- `hooks/hooks.json` needs a top-level `hooks` key; the event map alone fails to load.
- Reach bundled scripts through `${CLAUDE_PLUGIN_ROOT}`, not the project directory.
- Hooks nest: event, then groups, then handlers.

### What you'll do
Run the cell to see a project's hooks. Then do the tasks.

## Task 1
Write `to_plugin_path(path)` mapping a standalone path to its plugin path.

## Task 2
Write `hooks_file(settings)` producing the plugin's hooks.json content.

## Task 3
Write `check_hooks_json(text)` returning a list of errors.
