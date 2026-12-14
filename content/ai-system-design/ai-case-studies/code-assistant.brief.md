### What this is about
A code completion is only as good as what the model is shown. You choose which files from the repository to include within a budget, and make sure no secret goes with them.

### What you need to know
- The **prefix** is the code before the cursor.
- Relevant context is often the **definition** of something just used.
- The budget is in characters here.
- A prompt leaves your machine, so keys and private files must be removed first.

### What you'll do
Run the first cell to see a tiny repository and the code being typed. Then do both tasks.

## Task 1
Write `context(repo, prefix, budget=500)`, `repo` being `{file name: text}`.
- A file qualifies if it has `def name(` for a `name(` used in the prefix.
- Order files by how late in the prefix that use appears (nearest the cursor first).
- Add each while the total length fits the budget.

**Return** the file names.

## Task 2
Write `context(files, budget)`, `files` being `(path, text)` in priority order. **Return one string.**
- Skip `.env` files (including `.env.local`) and any text containing `"PRIVATE KEY"`.
- In assignments to names ending `KEY`, `TOKEN` or `SECRET`, replace the quoted value with `"[removed]"`.
- Append whole files that still fit within `budget`.
