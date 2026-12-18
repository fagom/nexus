## Bisect

`git bisect start`, `git bisect bad` (the current commit, broken), `git bisect good <old commit>` (known working). Git checks out the middle commit. Test, then `git bisect good` or `git bisect bad`; repeat. After about log2(N) steps it names the first bad commit. `git bisect reset` returns you to where you began.

## Automating it

`git bisect run <command>` runs the command at each step: exit code 0 means good, 1 to 127 (except 125) bad, 125 means skip this commit. Each commit should build and be testable, which small, working commits make true.

## Tracing a line

`git blame <file>` annotates each line with its last commit. `git log -S"text"` lists commits that changed the number of occurrences of `text`. `git log -L 10,20:file` shows the history of those lines.
