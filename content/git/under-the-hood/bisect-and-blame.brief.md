### What this is about
Two tools for asking "how did it get this way?". Bisect binary-searches history to find the first commit where something broke, and blame, log -L and log -S trace who changed a line and when a piece of text appeared.

### What you need to know
- `git bisect start <bad> <good>` then `git bisect run <command>`: exit 0 means good, 1 to 127 (not 125) bad, 125 skip.
- After a bisect run, `refs/bisect/bad` holds the first bad commit; read it before `git bisect reset`.
- `git blame --porcelain -L n,n file` prints a line `author <name>` for line `n`.
- `git log -S'text' --format=%H --reverse` lists the commits where the count of `text` changed, oldest first.

### What you'll do
Run the cells to bisect by hand. Then do the tasks: automate a bisect, find the author of a line, and find the commit that first introduced a piece of text.

## Task 1
Write `first_bad(repo, good, test)`. `good` is a commit where things worked, HEAD is broken, and `test` is a shell command that exits 0 when the code is fine and non-zero when broken. Return the hash of the first bad commit, and leave the repository on the branch you started on.

## Task 2
Write `author_of(repo, path, line)`. Return the name of the author of the commit that last changed line number `line` (counting from 1) of `path`.

## Task 3
Write `introduced_in(repo, text)`. Return the hash of the **oldest** commit that added the text `text` to the project, using the pickaxe.
