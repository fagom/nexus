### What this is about
Saving an uploaded file has two dangers: a name such as `../evil` that writes outside the folder, and a crash that leaves half a file.

### What you need to know
- `Files.lines` streams a large file; close it with try-with-resources.
- `path.toAbsolutePath().normalize()` removes `..`; then check the parent.
- Write to a temporary file, then `Files.move` with `ATOMIC_MOVE` and `REPLACE_EXISTING`.
- Delete the temporary file in `finally`.

### What you'll do
Run the first cell to stream a 100,000-line file. Then do the task.

## Task 1
Write `static Path save(Path base, String name, String content) throws IOException` in `Store`.
- `name` must be a file directly inside `base`; otherwise throw `IllegalArgumentException`.
- Replace an existing file atomically, leaving no temporary files.
- **Return** the final path.
