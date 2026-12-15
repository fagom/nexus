## 1
The agent gets tools shaped like a file system, which models handle well. It can save search results to a file and read back only the part it needs, instead of carrying everything in the conversation. `edit_file` replaces exact text, so reads come first.

## 2
By default files live in the graph state, visible only to that thread. A store backend keeps them across threads, a disk backend writes real files, and a composite routes paths, for example `/memories/` to the store and the rest to state.

## 3
A disk backend without restrictions lets a model, or a document that tricks it, read keys or overwrite code. Set a root directory, allow and deny paths, require approval for writes that matter and run risky work in a sandbox.
