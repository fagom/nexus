### What this is about
A deep agent has files of its own. Writing a large tool result to a file, and keeping only a note in the conversation, stops the context filling up. Paths from a model must be treated as hostile.

### What you need to know
- Files live in the agent's state, keyed by path.
- **Offloading**: save the full text, return a short pointer with a preview.
- `posixpath.normpath` resolves `..`; then check the result is still inside the root.
- A size limit stops an agent writing without end.

### What you'll do
Run the first cell: a scripted agent reads one file and writes another. Then do both tasks.

## Task 1
Write `offload(files, name, text, limit=200)`. If `text` is longer than `limit`, store it at `files["/results/<name>.txt"]` and return `"saved to <path>: <first 50 characters>"`. Otherwise return it unchanged.

## Task 2
Write `Files(root, limit)`:
- `write(path, text)`: resolve inside `root`; a path that escapes raises `PermissionError`; if all files together would exceed `limit` characters raise `ValueError` (overwriting replaces the old size).
- `read(path)`: the text.
