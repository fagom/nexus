## Standing cost

Every enabled plugin puts the name and description of each skill and agent into context on every turn. `claude plugin details <name>` shows the inventory and a projected token cost. A rough estimate is characters divided by four.

## State

`${CLAUDE_PLUGIN_DATA}` is a directory that is created on first reference and kept across updates. It is removed when the plugin is uninstalled from its last place unless the user keeps it. Treat it as a cache.

## Safe writes

Write to a temporary file in the same directory, then rename it over the target, so a reader never sees half a file.
