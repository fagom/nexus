### What this is about
Upgrading hundreds of projects has an order: libraries before the services that use them. Projects with nothing left to wait for can move together, as a **wave**.

### What you need to know
- This is a **topological sort** done level by level.
- A project is ready when all its dependencies are done.
- Projects that appear only as dependencies count too.
- If nothing is ready but work remains, there is a cycle.

### What you'll do
Run the first cell, then do the task.

## Task 1
Write `static List<List<String>> waves(Map<String, List<String>> deps)` in `Plan`, where `deps` maps a project to what it depends on.

**Return** the waves in order, each sorted by name. On a cycle throw `IllegalStateException` whose message names the stuck projects.
