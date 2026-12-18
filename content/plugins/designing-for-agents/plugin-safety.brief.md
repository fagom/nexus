### What this is about
Plugins run code as the user. You review a plugin's hooks and agents, compare the hosts it reaches with the hosts it declares, and diff the capabilities of two versions.

### What you need to know
- Hooks, servers and `bin/` executables execute; agents' tool lists define reach.
- `network.hosts` declares what a plugin contacts; compare it with what it does.
- Review updates by capability added, not by lines changed.

### What you'll do
Run the cell to see a plugin as data. Then do the tasks.

## Task 1
Write `review(plugin)` returning findings.

## Task 2
Write `reached_hosts(plugin)` and `undeclared(plugin)`.

## Task 3
Write `capability_diff(old, new)` returning what the new version adds.
