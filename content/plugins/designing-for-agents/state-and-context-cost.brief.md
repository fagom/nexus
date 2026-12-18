### What this is about
Enabled plugins cost context every turn, and plugin state must survive updates, crashes and format changes. You estimate cost, read and write state safely, and migrate stored versions.

### What you need to know
- Names and descriptions are in context every turn; estimate with about four characters per token.
- Read defensively and write by temporary file then rename.
- Store a version in the state and migrate in single steps; refuse newer data.

### What you'll do
Run the cell to see components and a fake filesystem. Then do the tasks.

## Task 1
Write `context_cost(components, chars_per_token=4)`.

## Task 2
Write `load_state` and `save_state` for the fake filesystem.

## Task 3
Write `migrate(state, migrations, target)`.
