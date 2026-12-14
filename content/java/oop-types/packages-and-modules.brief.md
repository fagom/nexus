### What this is about
Two libraries often want different versions of a third. Build tools must choose one. You implement Maven's rule, **nearest wins**, which explains many "why is this old version here?" puzzles.

### What you need to know
- A coordinate here is `"library:version"`.
- **Breadth-first** means all direct dependencies first, then theirs: a queue does this.
- The first version met of a library is chosen; later ones are ignored, along with their dependencies.
- `LinkedHashMap` remembers insertion order; `putIfAbsent` returns null when it added.

### What you'll do
Run the first cell to see Java's own modules. Then do the task.

## Task 1
Write `static Map<String, String> resolve(Map<String, List<String>> deps, List<String> roots)` in `Resolver`.

Walk breadth-first from `roots` in order. **Return** library → chosen version, in the order chosen, following only the winners' dependencies.
