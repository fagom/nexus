### What this is about
A plugin's version is a pin: updates reach users only when it changes. You bump versions, check a release the way the tag command does, and choose major, minor or patch.

### What you need to know
- The tag is `{name}--v{version}`; the tag command refuses version mismatches and dirty trees.
- `plugin.json` wins over the marketplace entry's version.
- Removals and breaking option changes are major; new capability is minor.

### What you'll do
Run the cell to see a manifest and an entry. Then do the tasks.

## Task 1
Write `bump(version, part)`.

## Task 2
Write `release_check(plugin_json, entry, existing_tags, dirty)`.

## Task 3
Write `suggest_bump(old, new)` for two inventories.
