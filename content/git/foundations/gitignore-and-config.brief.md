### What this is about
Not everything in a project folder belongs in history. `.gitignore` keeps generated files and secrets out, and configuration sets who you are and how Git behaves. You write ignore rules, then fix the common mistake of a file that was committed before it was ignored.

### What you need to know
- `.gitignore` only affects files that are **not yet tracked**.
- `!pattern` re-includes a file an earlier pattern ignored; the last matching rule wins.
- `git check-ignore -v <path>` shows which rule matched.
- `git rm --cached <path>` stops tracking a file and keeps it on disk.
- Configuration has three scopes (system, global, local) and the closest wins.

### What you'll do
Run the cells to see ignore rules and local configuration at work. Then do the tasks: write rules with an exception, untrack a committed file, and set an alias.

## Task 1
Write `ignore_rules(repo)`. Create a `.gitignore` in the repository so that every `*.log` file at any depth and the `build/` folder are ignored, **except** `important.log`, which must stay visible to Git.

## Task 2
Write `untrack(repo, path)`. The file `path` was committed by mistake, and is already listed in `.gitignore`. Stop tracking it and commit that change, but **keep the file on disk**.

## Task 3
Write `set_up_repo(repo)`. Using local configuration for this repository, set the author name to `Asha Rao` and email to `asha@example.com`, and define an alias `lg` for `log --oneline`. Then make sure the alias works.
