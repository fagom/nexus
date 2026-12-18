### What this is about
The everyday loop of Git: edit, check the state, stage, commit, and read the result back. You practise committing every kind of change and telling staged edits from unstaged ones.

### What you need to know
- `git add -A` stages new, changed and deleted files; `git commit -m` records them.
- `git diff` shows unstaged changes. `git diff --cached` shows what is staged.
- A file can have both staged and unstaged changes at the same time.
- `git log --format=%s -- <path>` lists subjects of the commits that touched one path.

### What you'll do
Run the cells to see status change as you stage and commit. Then do the tasks: save every kind of change in one commit, report where each change is, and find the commits that touched a file.

## Task 1
Write `save_all(repo, message)`. The working folder contains edited, deleted and brand new files. Commit **all** of them in one commit, and **return** the short hash of the new commit. Nothing may be left uncommitted.

## Task 2
Write `where_are_my_changes(repo)`. **Return** `{"unstaged": [...], "staged": [...]}`. Each list holds the **sorted** paths of files with unstaged changes and files with staged changes. A file with both kinds of change appears in both lists.

## Task 3
Write `commits_touching(repo, path)`. **Return** the list of commit subjects, newest first, of the commits that changed `path`. Follow the file through a rename, so that commits made under its old name are included.
